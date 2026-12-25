import WebKit

final class BrowserTab {
    enum State {
        case start
        case web
        case error
    }

    let webView: WKWebView
    let isPrivate: Bool
    var state: State = .start
    var failedURL: URL?
    var lastRequestedURL: URL?

    init(webView: WKWebView, isPrivate: Bool) {
        self.webView = webView
        self.isPrivate = isPrivate
    }

    var displayTitle: String {
        switch state {
        case .start:
            return isPrivate ? "Nueva pestaña privada" : "Nueva pestaña"
        case .error:
            if let title = webView.title, !title.isEmpty { return title }
            return "No se pudo cargar"
        case .web:
            if let title = webView.title, !title.isEmpty { return title }
            if let host = webView.url?.host, !host.isEmpty { return host }
            return "Página web"
        }
    }

    var displaySubtitle: String {
        let body: String
        switch state {
        case .start:
            body = isPrivate ? "Página de inicio privada" : "Página de inicio"
        case .error:
            body = UrlUtils.prettyURL(failedURL?.absoluteString ?? "")
        case .web:
            let url = webView.url?.absoluteString ?? lastRequestedURL?.absoluteString ?? ""
            body = UrlUtils.prettyURL(url)
        }
        return isPrivate ? "Privada · " + body : body
    }
}
