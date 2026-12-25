import UIKit
import WebKit

enum DownloadFiles {
    static var directory: URL {
        let docs = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask).first
            ?? URL(fileURLWithPath: NSTemporaryDirectory())
        let dir = docs.appendingPathComponent("Descargas", isDirectory: true)
        try? FileManager.default.createDirectory(at: dir, withIntermediateDirectories: true)
        return dir
    }

    static func files() -> [URL] {
        let urls = (try? FileManager.default.contentsOfDirectory(at: directory, includingPropertiesForKeys: [.contentModificationDateKey, .fileSizeKey], options: [.skipsHiddenFiles])) ?? []
        return urls.sorted { lhs, rhs in
            let l = (try? lhs.resourceValues(forKeys: [.contentModificationDateKey]).contentModificationDate) ?? .distantPast
            let r = (try? rhs.resourceValues(forKeys: [.contentModificationDateKey]).contentModificationDate) ?? .distantPast
            return l > r
        }
    }
}

extension BrowserViewController: UITextFieldDelegate {
    func textFieldDidBeginEditing(_ textField: UITextField) {
        DispatchQueue.main.async {
            textField.selectedTextRange = textField.textRange(from: textField.beginningOfDocument, to: textField.endOfDocument)
        }
    }

    func textFieldShouldReturn(_ textField: UITextField) -> Bool {
        let text = textField.text ?? ""
        textField.resignFirstResponder()
        guard let target = UrlUtils.resolveInput(text, engine: store.searchEngine), let url = URL(string: target),
              let tab = activeTab else { return false }
        loadURL(url, in: tab)
        return true
    }

    func textFieldDidEndEditing(_ textField: UITextField) {
        updateBrowserUI()
    }
}

extension BrowserViewController: WKNavigationDelegate, WKUIDelegate {
    func tab(for webView: WKWebView) -> BrowserTab? {
        tabs.first { $0.webView === webView }
    }

    func webView(_ webView: WKWebView, decidePolicyFor navigationAction: WKNavigationAction,
                 decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        guard let url = navigationAction.request.url else { decisionHandler(.cancel); return }
        let scheme = url.scheme?.lowercased() ?? ""
        if UrlUtils.externalSchemes.contains(scheme) {
            UIApplication.shared.open(url, options: [:], completionHandler: nil)
            decisionHandler(.cancel)
            return
        }
        if let host = url.host?.lowercased(), host == Pages.startHost || host == Pages.errorHost {
            // La carga inicial de las páginas internas (loadHTMLString) se permite tal cual.
            if navigationAction.navigationType == .other, url.path.isEmpty || url.path == "/" {
                decisionHandler(.allow)
                return
            }
            decisionHandler(.cancel)
            handleInternalURL(url, host: host, tab: tab(for: webView))
            return
        }
        if navigationAction.shouldPerformDownload {
            decisionHandler(.download)
            return
        }
        if !["http", "https", "about", "data", "blob", "javascript"].contains(scheme) {
            if UIApplication.shared.canOpenURL(url) {
                UIApplication.shared.open(url, options: [:], completionHandler: nil)
            }
            decisionHandler(.cancel)
            return
        }
        let tab = tab(for: webView)
        let isMainFrame = navigationAction.targetFrame?.isMainFrame == true
        if isMainFrame, let tab = tab, scheme == "http" || scheme == "https" {
            tab.state = .web
            tab.failedURL = nil
            tab.lastRequestedURL = url
        }
        if isMainFrame, scheme == "http" {
            if let upgraded = Security.upgradedURL(url, enabled: store.settings.httpsOnly) {
                tab?.lastRequestedURL = upgraded
                decisionHandler(.cancel)
                webView.load(URLRequest(url: upgraded))
                return
            }
        }
        decisionHandler(.allow)
    }

    func webView(_ webView: WKWebView, decidePolicyFor navigationResponse: WKNavigationResponse,
                 decisionHandler: @escaping (WKNavigationResponsePolicy) -> Void) {
        if let http = navigationResponse.response as? HTTPURLResponse,
           let disposition = http.value(forHTTPHeaderField: "Content-Disposition")?.lowercased(),
           disposition.contains("attachment") {
            decisionHandler(.download)
            return
        }
        decisionHandler(navigationResponse.canShowMIMEType ? .allow : .download)
    }

    func webView(_ webView: WKWebView, didStartProvisionalNavigation navigation: WKNavigation!) {
        if tab(for: webView) === activeTab { updateBrowserUI() }
    }

    func webView(_ webView: WKWebView, didCommit navigation: WKNavigation!) {
        if tab(for: webView) === activeTab { updateBrowserUI() }
    }

    func webView(_ webView: WKWebView, didFinish navigation: WKNavigation!) {
        guard let tab = tab(for: webView) else { return }
        if tab.state == .web {
            let host = webView.url?.host?.lowercased() ?? ""
            if host == Pages.startHost {
                tab.state = .start
                tab.failedURL = nil
                tab.lastRequestedURL = nil
            } else if host == Pages.errorHost {
                tab.state = .error
            } else if let scheme = webView.url?.scheme?.lowercased(), scheme == "http" || scheme == "https",
                      let url = webView.url?.absoluteString {
                tab.failedURL = nil
                store.addHistory(title: webView.title ?? "", url: url, isPrivate: tab.isPrivate)
            }
        }
        if tab === activeTab { updateBrowserUI() }
    }

    func webView(_ webView: WKWebView, didFailProvisionalNavigation navigation: WKNavigation!, withError error: Error) {
        handleFailure(error, in: tab(for: webView))
    }

    func webView(_ webView: WKWebView, didFail navigation: WKNavigation!, withError error: Error) {
        handleFailure(error, in: tab(for: webView))
    }

    private func handleFailure(_ error: Error, in tab: BrowserTab?) {
        guard let tab = tab else { return }
        let ns = error as NSError
        if ns.domain == NSURLErrorDomain && ns.code == NSURLErrorCancelled { return }
        if ns.code == 102 || ns.code == 999 { return }
        let webView = tab.webView
        if let currentHost = webView.url?.host?.lowercased(), currentHost == Pages.startHost || currentHost == Pages.errorHost {
            return
        }
        let failed = webView.url ?? tab.lastRequestedURL
        if let host = failed?.host?.lowercased(), host == Pages.startHost || host == Pages.errorHost { return }
        tab.failedURL = failed
        tab.state = .error
        let info = Pages.describe(error)
        let html = Pages.errorPage(title: info.title, message: info.message, detail: failed?.absoluteString ?? "")
        webView.loadHTMLString(html, baseURL: URL(string: "https://\(Pages.errorHost)/"))
        if tab === activeTab { updateBrowserUI() }
    }

    func handleInternalURL(_ url: URL, host: String, tab: BrowserTab?) {
        guard let tab = tab else { return }
        let path = url.path
        let items = URLComponents(url: url, resolvingAgainstBaseURL: false)?.queryItems ?? []
        if host == Pages.startHost && path == "/search" {
            let query = items.first(where: { $0.name == "q" })?.value ?? ""
            if let target = UrlUtils.resolveInput(query, engine: store.searchEngine), let targetURL = URL(string: target) {
                loadURL(targetURL, in: tab)
            }
            return
        }
        if host == Pages.startHost && path == "/apps" {
            openApps()
            return
        }
        if host == Pages.errorHost && path == "/retry" {
            if let failed = tab.failedURL {
                loadURL(failed, in: tab)
            } else {
                loadStartPage(tab)
            }
            return
        }
        loadStartPage(tab)
    }

    // MARK: WKUIDelegate

    func webView(_ webView: WKWebView, createWebViewWith configuration: WKWebViewConfiguration,
                 for navigationAction: WKNavigationAction, windowFeatures: WKWindowFeatures) -> WKWebView? {
        if let url = navigationAction.request.url, let scheme = url.scheme?.lowercased(),
           UrlUtils.externalSchemes.contains(scheme) {
            UIApplication.shared.open(url, options: [:], completionHandler: nil)
            return nil
        }
        let privateMode = tab(for: webView)?.isPrivate ?? false
        if privateMode { configuration.websiteDataStore = privateDataStore }
        let newTab = addTab(isPrivate: privateMode, loadStart: false, configuration: configuration, select: true)
        newTab.state = .web
        newTab.failedURL = nil
        newTab.lastRequestedURL = navigationAction.request.url
        return newTab.webView
    }

    func webView(_ webView: WKWebView, runJavaScriptAlertPanelWithMessage message: String,
                 initiatedByFrame frame: WKFrameInfo, completionHandler: @escaping () -> Void) {
        let host = frame.request.url?.host ?? "Esta página"
        let alert = UIAlertController(title: host, message: message.isEmpty ? " " : message, preferredStyle: .alert)
        alert.addAction(UIAlertAction(title: "Aceptar", style: .default) { _ in completionHandler() })
        present(alert, animated: true)
    }

    func webView(_ webView: WKWebView, runJavaScriptConfirmPanelWithMessage message: String,
                 initiatedByFrame frame: WKFrameInfo, completionHandler: @escaping (Bool) -> Void) {
        let host = frame.request.url?.host ?? "Esta página"
        let alert = UIAlertController(title: host, message: message.isEmpty ? " " : message, preferredStyle: .alert)
        alert.addAction(UIAlertAction(title: "Cancelar", style: .cancel) { _ in completionHandler(false) })
        alert.addAction(UIAlertAction(title: "Aceptar", style: .default) { _ in completionHandler(true) })
        present(alert, animated: true)
    }

    func webView(_ webView: WKWebView, runJavaScriptTextInputPanelWithPrompt prompt: String,
                 defaultText: String?, initiatedByFrame frame: WKFrameInfo,
                 completionHandler: @escaping (String?) -> Void) {
        let host = frame.request.url?.host ?? "Esta página"
        let alert = UIAlertController(title: host, message: prompt.isEmpty ? " " : prompt, preferredStyle: .alert)
        alert.addTextField { field in
            field.text = defaultText
            field.autocapitalizationType = .none
            field.autocorrectionType = .no
        }
        alert.addAction(UIAlertAction(title: "Cancelar", style: .cancel) { _ in completionHandler(nil) })
        alert.addAction(UIAlertAction(title: "Aceptar", style: .default) { _ in
            completionHandler(alert.textFields?.first?.text)
        })
        present(alert, animated: true)
    }

    @available(iOS 15.0, *)
    func webView(_ webView: WKWebView, requestMediaCapturePermissionFor origin: WKSecurityOrigin,
                 initiatedByFrame frame: WKFrameInfo, type: WKMediaCaptureType,
                 decisionHandler: @escaping (WKPermissionDecision) -> Void) {
        let what: String
        switch type {
        case .camera: what = "usar la cámara"
        case .microphone: what = "usar el micrófono"
        case .cameraAndMicrophone: what = "usar la cámara y el micrófono"
        @unknown default: what = "usar la cámara o el micrófono"
        }
        let alert = UIAlertController(
            title: "Permiso del sitio",
            message: "\(origin.host) quiere \(what).",
            preferredStyle: .alert
        )
        alert.addAction(UIAlertAction(title: "Bloquear", style: .cancel) { _ in decisionHandler(.deny) })
        alert.addAction(UIAlertAction(title: "Permitir", style: .default) { _ in decisionHandler(.grant) })
        present(alert, animated: true)
    }
}

extension BrowserViewController: WKDownloadDelegate {
    func webView(_ webView: WKWebView, navigationAction: WKNavigationAction, didBecome download: WKDownload) {
        download.delegate = self
    }

    func webView(_ webView: WKWebView, navigationResponse: WKNavigationResponse, didBecome download: WKDownload) {
        download.delegate = self
    }

    func download(_ download: WKDownload, decideDestinationUsing response: URLResponse,
                  suggestedFilename: String, completionHandler: @escaping (URL?) -> Void) {
        let raw = suggestedFilename.isEmpty ? "descarga" : suggestedFilename
        let safe = raw.replacingOccurrences(of: "/", with: "_").replacingOccurrences(of: "\\", with: "_")
        let dir = DownloadFiles.directory
        var dest = dir.appendingPathComponent(safe)
        if FileManager.default.fileExists(atPath: dest.path) {
            let base = dest.deletingPathExtension().lastPathComponent
            let ext = dest.pathExtension
            var number = 1
            while FileManager.default.fileExists(atPath: dest.path) {
                let name = ext.isEmpty ? "\(base) (\(number))" : "\(base) (\(number)).\(ext)"
                dest = dir.appendingPathComponent(name)
                number += 1
            }
        }
        completionHandler(dest)
    }

    func downloadDidFinish(_ download: WKDownload) {
        UINotificationFeedbackGenerator().notificationOccurred(.success)
    }

    func download(_ download: WKDownload, didFailWithError error: Error, resumeData: Data?) {
        let ns = error as NSError
        if ns.domain == NSURLErrorDomain && ns.code == NSURLErrorCancelled { return }
        let alert = UIAlertController(title: "Descarga fallida", message: error.localizedDescription, preferredStyle: .alert)
        alert.addAction(UIAlertAction(title: "Aceptar", style: .default))
        present(alert, animated: true)
    }
}
