import UIKit
import WebKit

final class BrowserViewController: UIViewController {
    let store = BrowserStore()
    let userContentController = WKUserContentController()
    let privateDataStore = WKWebsiteDataStore.nonPersistent()

    var tabs: [BrowserTab] = []
    var activeIndex: Int = 0
    var observations: [NSKeyValueObservation] = []
    var activeRuleList: WKContentRuleList?
    var ruleGeneration = 0
    var appliedRulesSignature: String?
    var rulesApplied = false
    var lastSendDnt: Bool?

    private static let privacyScriptSource = """
    (function () {
        try {
            Object.defineProperty(navigator, 'doNotTrack', {
                get: function () { return '1'; },
                configurable: true
            });
        } catch (e) {}
        try {
            Object.defineProperty(navigator, 'globalPrivacyControl', {
                get: function () { return true; },
                configurable: true
            });
        } catch (e) {}
    })();
    """

    let topBar = UIView()
    let bottomBar = UIView()
    let webContainer = UIView()
    let addressField = UITextField()
    let securityButton = UIButton(type: .system)
    let bookmarkButton = UIButton(type: .system)
    let reloadButton = UIButton(type: .system)
    let tabsButton = UIButton(type: .system)
    let backButton = UIButton(type: .system)
    let forwardButton = UIButton(type: .system)
    let homeButton = UIButton(type: .system)
    let menuButton = UIButton(type: .system)
    let progressView = UIProgressView(progressViewStyle: .bar)

    var activeTab: BrowserTab? {
        guard activeIndex >= 0, activeIndex < tabs.count else { return nil }
        return tabs[activeIndex]
    }

    deinit {
        observations.forEach { $0.invalidate() }
    }

    override func viewDidLoad() {
        super.viewDidLoad()
        view.backgroundColor = .systemBackground
        buildInterface()
        applyTheme()
        applyPrivacyScripts(reloadIfChanged: false)
        if store.consumeClearPending() { clearWebsiteData() }
        addTab(isPrivate: false, loadStart: true)
        applySecurityRules(reloadOnChange: false)
    }

    override func viewDidAppear(_ animated: Bool) {
        super.viewDidAppear(animated)
        applyTheme()
    }

    func makeBarButton(_ symbol: String, action: Selector) -> UIButton {
        let button = UIButton(type: .system)
        let config = UIImage.SymbolConfiguration(pointSize: 18, weight: .medium)
        button.setImage(UIImage(systemName: symbol, withConfiguration: config), for: .normal)
        button.addTarget(self, action: action, for: .touchUpInside)
        button.translatesAutoresizingMaskIntoConstraints = false
        button.widthAnchor.constraint(equalToConstant: 38).isActive = true
        button.heightAnchor.constraint(equalToConstant: 40).isActive = true
        return button
    }

    private func buildInterface() {
        topBar.backgroundColor = .secondarySystemBackground
        bottomBar.backgroundColor = .secondarySystemBackground
        webContainer.backgroundColor = .systemBackground
        for bar in [topBar, bottomBar, webContainer, progressView] {
            bar.translatesAutoresizingMaskIntoConstraints = false
            view.addSubview(bar)
        }

        securityButton.addTarget(self, action: #selector(openSecurity), for: .touchUpInside)
        securityButton.translatesAutoresizingMaskIntoConstraints = false
        securityButton.widthAnchor.constraint(equalToConstant: 32).isActive = true
        securityButton.heightAnchor.constraint(equalToConstant: 38).isActive = true

        addressField.delegate = self
        addressField.borderStyle = .none
        addressField.backgroundColor = .tertiarySystemFill
        addressField.layer.cornerRadius = 18
        addressField.clipsToBounds = true
        addressField.font = .systemFont(ofSize: 15)
        addressField.keyboardType = .webSearch
        addressField.returnKeyType = .go
        addressField.autocapitalizationType = .none
        addressField.autocorrectionType = .no
        addressField.spellCheckingType = .no
        addressField.clearButtonMode = .whileEditing
        addressField.textContentType = .URL
        addressField.leftView = UIView(frame: CGRect(x: 0, y: 0, width: 12, height: 1))
        addressField.leftViewMode = .always
        addressField.translatesAutoresizingMaskIntoConstraints = false
        addressField.heightAnchor.constraint(equalToConstant: 36).isActive = true

        bookmarkButton.addTarget(self, action: #selector(toggleBookmark), for: .touchUpInside)
        reloadButton.addTarget(self, action: #selector(reloadOrStop), for: .touchUpInside)
        bookmarkButton.translatesAutoresizingMaskIntoConstraints = false
        reloadButton.translatesAutoresizingMaskIntoConstraints = false
        bookmarkButton.widthAnchor.constraint(equalToConstant: 34).isActive = true
        reloadButton.widthAnchor.constraint(equalToConstant: 34).isActive = true

        let topStack = UIStackView(arrangedSubviews: [securityButton, addressField, bookmarkButton, reloadButton])
        topStack.axis = .horizontal
        topStack.alignment = .center
        topStack.spacing = 6
        topStack.translatesAutoresizingMaskIntoConstraints = false
        topBar.addSubview(topStack)

        backButton.addTarget(self, action: #selector(goBack), for: .touchUpInside)
        forwardButton.addTarget(self, action: #selector(goForward), for: .touchUpInside)
        homeButton.addTarget(self, action: #selector(goHome), for: .touchUpInside)
        tabsButton.addTarget(self, action: #selector(openTabs), for: .touchUpInside)
        menuButton.addTarget(self, action: #selector(openMenu), for: .touchUpInside)
        for button in [backButton, forwardButton, homeButton, tabsButton, menuButton] {
            button.translatesAutoresizingMaskIntoConstraints = false
            button.heightAnchor.constraint(equalToConstant: 44).isActive = true
        }
        tabsButton.setImage(UIImage(systemName: "square.on.square"), for: .normal)
        tabsButton.titleLabel?.font = .systemFont(ofSize: 12, weight: .semibold)
        tabsButton.semanticContentAttribute = .forceLeftToRight
        tabsButton.tintColor = .label
        let bottomStack = UIStackView(arrangedSubviews: [backButton, forwardButton, homeButton, tabsButton, menuButton])
        bottomStack.axis = .horizontal
        bottomStack.distribution = .fillEqually
        bottomStack.alignment = .center
        bottomStack.translatesAutoresizingMaskIntoConstraints = false
        bottomBar.addSubview(bottomStack)

        progressView.progressTintColor = .systemBlue
        progressView.trackTintColor = .clear
        progressView.isHidden = true

        NSLayoutConstraint.activate([
            topBar.topAnchor.constraint(equalTo: view.topAnchor),
            topBar.leadingAnchor.constraint(equalTo: view.leadingAnchor),
            topBar.trailingAnchor.constraint(equalTo: view.trailingAnchor),

            topStack.topAnchor.constraint(equalTo: view.safeAreaLayoutGuide.topAnchor, constant: 4),
            topStack.leadingAnchor.constraint(equalTo: topBar.leadingAnchor, constant: 8),
            topStack.trailingAnchor.constraint(equalTo: topBar.trailingAnchor, constant: -8),
            topStack.heightAnchor.constraint(equalToConstant: 42),
            topBar.bottomAnchor.constraint(equalTo: topStack.bottomAnchor, constant: 5),

            progressView.topAnchor.constraint(equalTo: topBar.bottomAnchor),
            progressView.leadingAnchor.constraint(equalTo: view.leadingAnchor),
            progressView.trailingAnchor.constraint(equalTo: view.trailingAnchor),
            progressView.heightAnchor.constraint(equalToConstant: 2),

            webContainer.topAnchor.constraint(equalTo: progressView.bottomAnchor),
            webContainer.leadingAnchor.constraint(equalTo: view.leadingAnchor),
            webContainer.trailingAnchor.constraint(equalTo: view.trailingAnchor),
            webContainer.bottomAnchor.constraint(equalTo: bottomBar.topAnchor),

            bottomBar.leadingAnchor.constraint(equalTo: view.leadingAnchor),
            bottomBar.trailingAnchor.constraint(equalTo: view.trailingAnchor),
            bottomBar.bottomAnchor.constraint(equalTo: view.bottomAnchor),

            bottomStack.topAnchor.constraint(equalTo: bottomBar.topAnchor, constant: 4),
            bottomStack.leadingAnchor.constraint(equalTo: bottomBar.leadingAnchor, constant: 4),
            bottomStack.trailingAnchor.constraint(equalTo: bottomBar.trailingAnchor, constant: -4),
            bottomStack.bottomAnchor.constraint(equalTo: view.safeAreaLayoutGuide.bottomAnchor, constant: -2)
        ])
    }

    // MARK: - Pestañas

    @discardableResult
    func addTab(isPrivate: Bool, loadStart: Bool, configuration: WKWebViewConfiguration? = nil, select: Bool = true) -> BrowserTab {
        let config = configuration ?? WKWebViewConfiguration()
        config.userContentController = userContentController
        if configuration == nil {
            config.websiteDataStore = isPrivate ? privateDataStore : .default()
        }
        config.defaultWebpagePreferences.allowsContentJavaScript = true
        config.preferences.javaScriptCanOpenWindowsAutomatically = true
        config.allowsInlineMediaPlayback = true

        let webView = WKWebView(frame: .zero, configuration: config)
        webView.navigationDelegate = self
        webView.uiDelegate = self
        webView.allowsBackForwardNavigationGestures = true
        webView.allowsLinkPreview = true
        webView.customUserAgent = store.settings.desktopSites ? UrlUtils.desktopUA : nil
        let tab = BrowserTab(webView: webView, isPrivate: isPrivate)
        tabs.append(tab)
        if select {
            activeIndex = tabs.count - 1
            setActiveTab()
        } else {
            updateBrowserUI()
        }
        if loadStart { loadHome(for: tab) }
        return tab
    }

    func loadHome(for tab: BrowserTab) {
        if store.settings.homepage != "start", let url = URL(string: store.settings.homepage) {
            tab.webView.load(URLRequest(url: url))
            tab.state = .web
            tab.lastRequestedURL = url
        } else {
            loadStartPage(tab)
        }
    }

    func setActiveTab() {
        guard let tab = activeTab else { return }
        webContainer.subviews.forEach { $0.removeFromSuperview() }
        let webView = tab.webView
        webView.translatesAutoresizingMaskIntoConstraints = false
        webContainer.addSubview(webView)
        NSLayoutConstraint.activate([
            webView.topAnchor.constraint(equalTo: webContainer.topAnchor),
            webView.leadingAnchor.constraint(equalTo: webContainer.leadingAnchor),
            webView.trailingAnchor.constraint(equalTo: webContainer.trailingAnchor),
            webView.bottomAnchor.constraint(equalTo: webContainer.bottomAnchor)
        ])
        if tab.isPrivate {
            topBar.backgroundColor = UIColor.systemPurple.withAlphaComponent(0.14)
            bottomBar.backgroundColor = UIColor.systemPurple.withAlphaComponent(0.14)
            view.tintColor = .systemPurple
        } else {
            topBar.backgroundColor = .secondarySystemBackground
            bottomBar.backgroundColor = .secondarySystemBackground
            view.tintColor = .systemBlue
        }
        observeActiveTab()
        updateBrowserUI()
    }

    func selectTab(webView: WKWebView) {
        guard let index = tabs.firstIndex(where: { $0.webView === webView }) else { return }
        activeIndex = index
        setActiveTab()
    }

    func closeTab(webView: WKWebView) {
        guard let index = tabs.firstIndex(where: { $0.webView === webView }) else { return }
        let closingWasActive = index == activeIndex
        let tab = tabs[index]
        if closingWasActive { observations.forEach { $0.invalidate() }; observations = [] }
        tab.webView.stopLoading()
        tab.webView.navigationDelegate = nil
        tab.webView.uiDelegate = nil
        tab.webView.removeFromSuperview()
        tabs.remove(at: index)
        if tab.isPrivate && !tabs.contains(where: { $0.isPrivate }) {
            purgePrivateData()
        }
        if tabs.isEmpty {
            activeIndex = 0
            addTab(isPrivate: false, loadStart: true)
            return
        }
        if index < activeIndex { activeIndex -= 1 }
        if closingWasActive {
            activeIndex = min(activeIndex, tabs.count - 1)
            setActiveTab()
        } else {
            updateBrowserUI()
        }
    }

    // MARK: - Carga

    func loadStartPage(_ tab: BrowserTab) {
        tab.state = .start
        tab.failedURL = nil
        tab.lastRequestedURL = nil
        let top = tab.isPrivate ? [] : store.topSites(limit: 4)
        let recent = tab.isPrivate ? [] : store.recent(limit: 4)
        let html = Pages.startPage(engine: store.searchEngine, apps: store.apps, top: top, recent: recent, isPrivate: tab.isPrivate)
        tab.webView.loadHTMLString(html, baseURL: URL(string: "https://\(Pages.startHost)/"))
        if tab === activeTab { updateBrowserUI() }
    }

    func loadURL(_ input: URL, in tab: BrowserTab) {
        let target = Security.upgradedURL(input, enabled: store.settings.httpsOnly) ?? input
        tab.state = .web
        tab.failedURL = nil
        tab.lastRequestedURL = target
        tab.webView.load(URLRequest(url: target))
        if tab === activeTab { updateBrowserUI() }
    }

    func navigateActive(to urlString: String) {
        guard let url = URL(string: urlString) else { return }
        if let tab = activeTab {
            loadURL(url, in: tab)
        } else {
            let tab = addTab(isPrivate: false, loadStart: false)
            loadURL(url, in: tab)
        }
    }

    func refreshStartPages() {
        for tab in tabs where tab.state == .start {
            loadStartPage(tab)
        }
    }

    // MARK: - Ajustes y seguridad

    func applyTheme() {
        switch store.settings.theme {
        case "light": view.window?.overrideUserInterfaceStyle = .light
        case "dark": view.window?.overrideUserInterfaceStyle = .dark
        default: view.window?.overrideUserInterfaceStyle = .unspecified
        }
    }

    func applySettings() {
        applyTheme()
        let desktop = store.settings.desktopSites
        for tab in tabs {
            let ua: String? = desktop ? UrlUtils.desktopUA : nil
            if tab.webView.customUserAgent != ua {
                tab.webView.customUserAgent = ua
                if tab.state == .web { tab.webView.reload() }
            }
        }
        applyPrivacyScripts()
        applySecurityRules()
        upgradeHTTPTabsIfNeeded()
        refreshStartPages()
        updateBrowserUI()
    }

    /// Instala el script de DNT/GPC en todas las páginas (equivalente a las cabeceras de PC).
    func applyPrivacyScripts(reloadIfChanged: Bool = true) {
        let wanted = store.settings.sendDnt
        userContentController.removeAllUserScripts()
        if wanted {
            let script = WKUserScript(source: Self.privacyScriptSource, injectionTime: .atDocumentStart,
                                      forMainFrameOnly: false)
            userContentController.addUserScript(script)
        }
        let changed = lastSendDnt != nil && lastSendDnt != wanted
        lastSendDnt = wanted
        if reloadIfChanged && changed { reloadWebTabs() }
    }

    func applySecurityRules(reloadOnChange: Bool = true) {
        let json = Security.ruleListJSON(store.settings)
        let signature = json ?? ""
        if rulesApplied && signature == appliedRulesSignature { return }
        ruleGeneration += 1
        let generation = ruleGeneration
        rulesApplied = false
        userContentController.removeAllContentRuleLists()
        activeRuleList = nil
        appliedRulesSignature = signature
        guard let json = json else {
            rulesApplied = true
            if reloadOnChange { reloadWebTabs() }
            return
        }
        WKContentRuleListStore.default().compileContentRuleList(
            forIdentifier: "NavegadorMovilReglas",
            encodedContentRuleList: json
        ) { [weak self] list, _ in
            DispatchQueue.main.async {
                // Si llega una compilación antigua o falla, no se marca como instalada
                // y la próxima aplicación de ajustes volverá a intentarlo.
                guard let self = self, generation == self.ruleGeneration, let list = list else { return }
                self.userContentController.add(list)
                self.activeRuleList = list
                self.rulesApplied = true
                if reloadOnChange { self.reloadWebTabs() }
            }
        }
    }

    func reloadWebTabs() {
        for tab in tabs where tab.state == .web && tab.webView.url?.scheme != nil {
            tab.webView.reload()
        }
    }

    func upgradeHTTPTabsIfNeeded() {
        guard store.settings.httpsOnly else { return }
        for tab in tabs where tab.state == .web {
            if let url = tab.webView.url, let upgraded = Security.upgradedURL(url, enabled: true) {
                loadURL(upgraded, in: tab)
            } else if let pending = tab.lastRequestedURL, tab.webView.isLoading == false,
                      let upgraded = Security.upgradedURL(pending, enabled: true) {
                loadURL(upgraded, in: tab)
            }
        }
    }

    func applySecuritySettings() {
        applyPrivacyScripts()
        applySecurityRules()
        upgradeHTTPTabsIfNeeded()
        updateBrowserUI()
    }

    func purgePrivateData() {
        let types = WKWebsiteDataStore.allWebsiteDataTypes()
        privateDataStore.removeData(ofTypes: types, modifiedSince: .distantPast) {}
    }

    func clearWebsiteData(reloadTabs: Bool = false) {
        let types = WKWebsiteDataStore.allWebsiteDataTypes()
        let group = DispatchGroup()
        group.enter()
        WKWebsiteDataStore.default().removeData(ofTypes: types, modifiedSince: .distantPast) {
            group.leave()
        }
        group.enter()
        privateDataStore.removeData(ofTypes: types, modifiedSince: .distantPast) {
            group.leave()
        }
        URLCache.shared.removeAllCachedResponses()
        if reloadTabs {
            // Recarga las webs abiertas cuando WebKit ya ha borrado cookies y caché,
            // para que se cierren las sesiones iniciadas igual que en la versión de PC.
            group.notify(queue: .main) { [weak self] in self?.reloadWebTabs() }
        }
    }

    func handleBackground() {
        if store.settings.clearOnExit {
            clearWebsiteData()
            store.markClearPending()
        }
    }

    // MARK: - Interfaz

    func updateBrowserUI() {
        guard let tab = activeTab else { return }
        let webView = tab.webView

        switch tab.state {
        case .start:
            if !addressField.isFirstResponder {
                addressField.text = ""
            }
            addressField.placeholder = "Buscar en \(store.searchEngine.name) o escribir dirección"
            securityButton.setImage(UIImage(systemName: "globe"), for: .normal)
            securityButton.tintColor = .secondaryLabel
            bookmarkButton.isEnabled = false
            bookmarkButton.setImage(UIImage(systemName: "star"), for: .normal)
            bookmarkButton.tintColor = .tertiaryLabel
        case .error:
            if !addressField.isFirstResponder {
                addressField.text = tab.failedURL?.absoluteString ?? ""
            }
            addressField.placeholder = "Dirección"
            securityButton.setImage(UIImage(systemName: "exclamationmark.triangle.fill"), for: .normal)
            securityButton.tintColor = .systemOrange
            bookmarkButton.isEnabled = false
            bookmarkButton.setImage(UIImage(systemName: "star"), for: .normal)
            bookmarkButton.tintColor = .tertiaryLabel
        case .web:
            if !addressField.isFirstResponder {
                addressField.text = webView.url?.absoluteString ?? tab.lastRequestedURL?.absoluteString ?? ""
            }
            addressField.placeholder = "Buscar o escribir dirección"
            let scheme = webView.url?.scheme?.lowercased() ?? ""
            if scheme == "https" {
                securityButton.setImage(UIImage(systemName: "lock.fill"), for: .normal)
                securityButton.tintColor = .systemGreen
            } else if scheme == "http" {
                securityButton.setImage(UIImage(systemName: "globe"), for: .normal)
                securityButton.tintColor = .systemOrange
            } else {
                securityButton.setImage(UIImage(systemName: "globe"), for: .normal)
                securityButton.tintColor = .secondaryLabel
            }
            if let url = webView.url?.absoluteString, url.hasPrefix("http") {
                let marked = store.isBookmarked(url: url)
                bookmarkButton.isEnabled = true
                bookmarkButton.setImage(UIImage(systemName: marked ? "star.fill" : "star"), for: .normal)
                bookmarkButton.tintColor = marked ? .systemYellow : .label
            } else {
                bookmarkButton.isEnabled = false
                bookmarkButton.setImage(UIImage(systemName: "star"), for: .normal)
                bookmarkButton.tintColor = .tertiaryLabel
            }
        }

        let loading = tab.state == .web && webView.isLoading
        reloadButton.setImage(UIImage(systemName: loading ? "xmark" : "arrow.clockwise"), for: .normal)
        backButton.isEnabled = webView.canGoBack
        forwardButton.isEnabled = webView.canGoForward
        backButton.tintColor = webView.canGoBack ? .label : .tertiaryLabel
        forwardButton.tintColor = webView.canGoForward ? .label : .tertiaryLabel
        tabsButton.setTitle(" \(tabs.count)", for: .normal)

        if loading {
            progressView.isHidden = false
            progressView.progress = Float(webView.estimatedProgress)
        } else {
            progressView.isHidden = true
            progressView.progress = 0
        }
    }

    func observeActiveTab() {
        observations.forEach { $0.invalidate() }
        observations = []
        guard let webView = activeTab?.webView else { return }
        observations.append(webView.observe(\.estimatedProgress, options: [.new]) { [weak self] _, _ in
            DispatchQueue.main.async { self?.updateBrowserUI() }
        })
        observations.append(webView.observe(\.isLoading, options: [.new]) { [weak self] _, _ in
            DispatchQueue.main.async { self?.updateBrowserUI() }
        })
        observations.append(webView.observe(\.url, options: [.new]) { [weak self] _, _ in
            DispatchQueue.main.async { self?.updateBrowserUI() }
        })
        observations.append(webView.observe(\.title, options: [.new]) { [weak self] _, _ in
            DispatchQueue.main.async { self?.updateBrowserUI() }
        })
        observations.append(webView.observe(\.canGoBack, options: [.new]) { [weak self] _, _ in
            DispatchQueue.main.async { self?.updateBrowserUI() }
        })
        observations.append(webView.observe(\.canGoForward, options: [.new]) { [weak self] _, _ in
            DispatchQueue.main.async { self?.updateBrowserUI() }
        })
    }

    // MARK: - Acciones

    @objc func goBack() {
        activeTab?.webView.goBack()
    }

    @objc func goForward() {
        activeTab?.webView.goForward()
    }

    @objc func goHome() {
        guard let tab = activeTab else { return }
        if store.settings.homepage != "start", let url = URL(string: store.settings.homepage) {
            loadURL(url, in: tab)
        } else {
            loadStartPage(tab)
        }
    }

    @objc func reloadOrStop() {
        guard let tab = activeTab else { return }
        switch tab.state {
        case .web:
            if tab.webView.isLoading { tab.webView.stopLoading() } else { tab.webView.reload() }
        case .start:
            loadStartPage(tab)
        case .error:
            if let failed = tab.failedURL { loadURL(failed, in: tab) } else { loadStartPage(tab) }
        }
        updateBrowserUI()
    }

    @objc func toggleBookmark() {
        guard let tab = activeTab, tab.state == .web, let url = tab.webView.url?.absoluteString,
              url.hasPrefix("http") else { return }
        _ = store.toggleBookmark(title: tab.webView.title ?? UrlUtils.prettyURL(url), url: url)
        updateBrowserUI()
    }

    @objc func openSecurity() {
        let panel = SecurityViewController(store: store) { [weak self] in self?.applySecuritySettings() }
        presentSheet(panel)
    }

    @objc func openTabs() {
        let snapshot = tabs
        let current = activeTab?.webView
        let panel = TabsViewController(
            tabs: snapshot,
            activeWebView: current,
            onSelect: { [weak self] webView in self?.selectTab(webView: webView) },
            onClose: { [weak self] webView in self?.closeTab(webView: webView) },
            onNew: { [weak self] isPrivate in _ = self?.addTab(isPrivate: isPrivate, loadStart: true) }
        )
        presentSheet(panel)
    }

    @objc func openMenu() {
        let sheet = UIAlertController(title: nil, message: nil, preferredStyle: .actionSheet)
        let actions: [(String, () -> Void)] = [
            ("Nueva pestaña", { [weak self] in _ = self?.addTab(isPrivate: false, loadStart: true) }),
            ("Nueva pestaña privada", { [weak self] in _ = self?.addTab(isPrivate: true, loadStart: true) }),
            ("Historial", { [weak self] in self?.openHistory() }),
            ("Marcadores", { [weak self] in self?.openBookmarks() }),
            ("Descargas", { [weak self] in self?.openDownloads() }),
            ("Apps", { [weak self] in self?.openApps() }),
            ("Seguridad y permisos", { [weak self] in self?.openSecurity() }),
            ("Comentarios y sugerencias", { [weak self] in self?.openComments() }),
            ("Ajustes", { [weak self] in self?.openSettings() }),
            ("Acerca de", { [weak self] in self?.showAbout() })
        ]
        for (title, handler) in actions {
            sheet.addAction(UIAlertAction(title: title, style: .default) { _ in handler() })
        }
        sheet.addAction(UIAlertAction(title: "Cancelar", style: .cancel))
        if let pop = sheet.popoverPresentationController {
            pop.sourceView = bottomBar
            pop.sourceRect = bottomBar.bounds
        }
        present(sheet, animated: true)
    }

    func openHistory() {
        presentSheet(HistoryViewController(store: store,
                                           onOpen: { [weak self] url in self?.navigateActive(to: url) },
                                           onHistoryCleared: { [weak self] in self?.refreshStartPages() }))
    }

    func openBookmarks() {
        presentSheet(BookmarksViewController(store: store,
                                             onOpen: { [weak self] url in self?.navigateActive(to: url) }))
    }

    func openDownloads() {
        presentSheet(DownloadsViewController())
    }

    func openApps() {
        presentSheet(AppsViewController(store: store,
                                        onOpen: { [weak self] url in self?.navigateActive(to: url) },
                                        onChanged: { [weak self] in self?.refreshStartPages() }))
    }

    func openComments() {
        presentSheet(CommentsViewController(store: store))
    }

    func openSettings() {
        let panel = SettingsViewController(
            store: store,
            onSettingsChanged: { [weak self] in self?.applySettings() },
            onSecurityChanged: { [weak self] in self?.applySecuritySettings() },
            onClearData: { [weak self] in self?.clearWebsiteData(reloadTabs: true) },
            onHistoryCleared: { [weak self] in self?.refreshStartPages() }
        )
        presentSheet(panel)
    }

    func showAbout() {
        let alert = UIAlertController(
            title: "Navegador Móvil",
            message: "Versión 1.2.0 para iPhone\n\nNavegador web con pestañas, modo privado, historial, marcadores, catálogo de apps, bloqueo de rastreadores y HTTPS obligatorio. Todo en español.\n\n¿Comentarios o sugerencias? Abre el menú ⋮ → «Comentarios y sugerencias» o escríbeme al privado: am4437612@gmail.com.",
            preferredStyle: .alert
        )
        alert.addAction(UIAlertAction(title: "Aceptar", style: .default))
        present(alert, animated: true)
    }

    func presentSheet(_ controller: UIViewController) {
        let nav = UINavigationController(rootViewController: controller)
        if let sheet = nav.sheetPresentationController {
            sheet.detents = [.large()]
            sheet.prefersGrabberVisible = true
        }
        present(nav, animated: true)
    }
}
