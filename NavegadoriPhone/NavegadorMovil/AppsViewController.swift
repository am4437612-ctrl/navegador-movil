import UIKit

/// Catálogo completo de apps: búsqueda, categorías, apps fijadas y apps propias.
final class AppsViewController: PanelTableViewController, UISearchResultsUpdating {
    private let store: BrowserStore
    private let onOpen: (String) -> Void
    private let onChanged: () -> Void
    private let searchController = UISearchController(searchResultsController: nil)
    private var query = ""
    private var sections: [(title: String, apps: [AppEntry])] = []

    init(store: BrowserStore, onOpen: @escaping (String) -> Void, onChanged: @escaping () -> Void) {
        self.store = store
        self.onOpen = onOpen
        self.onChanged = onChanged
        super.init()
    }

    required init?(coder: NSCoder) { fatalError("init(coder:) no implementado") }

    override func viewDidLoad() {
        super.viewDidLoad()
        title = "Apps"
        searchController.obscuresBackgroundDuringPresentation = false
        searchController.searchResultsUpdater = self
        searchController.searchBar.placeholder = "Buscar apps"
        navigationItem.searchController = searchController
        navigationItem.hidesSearchBarWhenScrolling = false
        definesPresentationContext = true
        navigationItem.leftBarButtonItem = UIBarButtonItem(barButtonSystemItem: .add, target: self, action: #selector(addTapped))
        refresh()
    }

    override func viewWillAppear(_ animated: Bool) {
        super.viewWillAppear(animated)
        refresh()
    }

    // MARK: - Filtros y secciones

    private static func fold(_ text: String) -> String {
        text.folding(options: [.caseInsensitive, .diacriticInsensitive], locale: Locale(identifier: "es_ES"))
    }

    private func refresh() {
        let foldedQuery = Self.fold(query)
        let filtered = store.apps.filter { app in
            guard !foldedQuery.isEmpty else { return true }
            let haystack = "\(app.name) \(app.url) \(app.category) \(UrlUtils.host(of: app.url))"
            return Self.fold(haystack).contains(foldedQuery)
        }

        var groups: [(title: String, apps: [AppEntry])] = []
        for category in Catalog.categories + [Catalog.customCategory] {
            let items = filtered.filter { $0.category == category }
            if !items.isEmpty {
                let label = category == Catalog.customCategory ? "Personalizadas" : category
                groups.append((label, items))
            }
        }
        let known = Set(Catalog.categories + [Catalog.customCategory])
        let others = filtered.filter { !known.contains($0.category) }
        if !others.isEmpty { groups.append(("Otras apps", others)) }
        sections = groups

        let pinned = store.pinnedApps.count
        navigationItem.prompt = "\(store.apps.count) apps · \(pinned) en Mis apps"

        if filtered.isEmpty {
            setEmptyMessage(query.isEmpty
                ? "No hay apps en el catálogo."
                : "Sin resultados\nNo hay apps que coincidan con «\(query)».")
        } else {
            setEmptyMessage(nil)
        }
        tableView.reloadData()
    }

    func updateSearchResults(for searchController: UISearchController) {
        query = (searchController.searchBar.text ?? "").trimmingCharacters(in: .whitespacesAndNewlines)
        refresh()
    }

    // MARK: - Tabla

    override func numberOfSections(in tableView: UITableView) -> Int {
        sections.count
    }

    override func tableView(_ tableView: UITableView, numberOfRowsInSection section: Int) -> Int {
        sections[section].apps.count
    }

    override func tableView(_ tableView: UITableView, titleForHeaderInSection section: Int) -> String? {
        sections[section].title
    }

    private func appAt(_ indexPath: IndexPath) -> AppEntry {
        sections[indexPath.section].apps[indexPath.row]
    }

    override func tableView(_ tableView: UITableView, cellForRowAt indexPath: IndexPath) -> UITableViewCell {
        let app = appAt(indexPath)
        let cell = UITableViewCell(style: .subtitle, reuseIdentifier: nil)
        var config = UIListContentConfiguration.subtitleCell()
        config.text = app.name
        let category = app.category == Catalog.customCategory ? "Personalizada" : app.category
        var host = UrlUtils.host(of: app.url)
        if host.hasPrefix("www.") { host.removeFirst(4) }
        config.secondaryText = "\(category) · \(host.isEmpty ? UrlUtils.prettyURL(app.url) : host)"
        config.image = AppIconRenderer.image(glyph: app.glyph, colorHex: app.color, size: 32)
        config.imageToTextPadding = 12
        cell.contentConfiguration = config

        let pin = UIButton(type: .system)
        pin.setImage(UIImage(systemName: app.pinned ? "star.fill" : "star"), for: .normal)
        pin.tintColor = app.pinned ? .systemYellow : .secondaryLabel
        pin.frame = CGRect(x: 0, y: 0, width: 36, height: 36)
        pin.accessibilityLabel = app.pinned ? "Quitar de Mis apps" : "Añadir a Mis apps"
        pin.addAction(UIAction { [weak self] _ in self?.togglePin(url: app.url) }, for: .touchUpInside)
        cell.accessoryView = pin
        return cell
    }

    override func tableView(_ tableView: UITableView, didSelectRowAt indexPath: IndexPath) {
        tableView.deselectRow(at: indexPath, animated: true)
        let url = appAt(indexPath).url
        let handler = onOpen
        dismiss(animated: true) { handler(url) }
    }

    override func tableView(_ tableView: UITableView, trailingSwipeActionsConfigurationForRowAt indexPath: IndexPath) -> UISwipeActionsConfiguration? {
        let app = appAt(indexPath)
        guard app.isCustom else { return nil }
        let action = UIContextualAction(style: .destructive, title: "Eliminar") { [weak self] _, _, completion in
            completion(true)
            self?.confirmDelete(app)
        }
        return UISwipeActionsConfiguration(actions: [action])
    }

    // MARK: - Acciones

    private func togglePin(url: String) {
        store.togglePinned(url: url)
        refresh()
        onChanged()
    }

    private func confirmDelete(_ app: AppEntry) {
        confirmAction(
            title: "Eliminar app",
            message: "¿Quitar «\(app.name)» de tus apps personalizadas?\n\nTambién desaparecerá de Mis apps.",
            actionTitle: "Eliminar"
        ) { [weak self] in
            guard let self = self else { return }
            self.store.deleteCustomApp(url: app.url)
            self.refresh()
            self.onChanged()
        }
    }

    @objc private func addTapped() {
        let alert = UIAlertController(
            title: "Añadir app personalizada",
            message: "Escribe un nombre y una dirección web. Se añadirá a Mis apps en la página de inicio.",
            preferredStyle: .alert
        )
        alert.addTextField { field in
            field.placeholder = "Nombre (ej. Mi correo)"
            field.autocapitalizationType = .words
            field.autocorrectionType = .no
        }
        alert.addTextField { field in
            field.placeholder = "Dirección (ej. correo.ejemplo.com)"
            field.keyboardType = .URL
            field.autocapitalizationType = .none
            field.autocorrectionType = .no
        }
        alert.addAction(UIAlertAction(title: "Cancelar", style: .cancel))
        alert.addAction(UIAlertAction(title: "Añadir", style: .default) { [weak self, weak alert] _ in
            guard let self = self else { return }
            let name = (alert?.textFields?.first?.text ?? "").trimmingCharacters(in: .whitespacesAndNewlines)
            let rawURL = alert?.textFields?.last?.text ?? ""
            guard !name.isEmpty else {
                self.showMessage("Falta el nombre", "Escribe un nombre para la app.")
                return
            }
            guard let normalized = UrlUtils.normalizeURLOnly(rawURL) else {
                self.showMessage("Dirección no válida", "Introduce una dirección web válida (por ejemplo, ejemplo.com).")
                return
            }
            self.finishAdd(name: name, normalized: normalized)
        })
        present(alert, animated: true)
    }

    private func finishAdd(name: String, normalized: String) {
        if let existing = store.apps.first(where: { $0.url == normalized }) {
            if existing.pinned {
                clearSearch()
                showMessage("App ya en el catálogo", "«\(existing.name)» ya está en el catálogo y en Mis apps.")
                return
            }
            store.togglePinned(url: normalized)
            onChanged()
            clearSearch()
            showMessage("App ya en el catálogo", "«\(existing.name)» ya estaba en el catálogo: añadida a Mis apps.")
            return
        }
        guard store.addCustomApp(name: name, normalizedURL: normalized) != nil else {
            showMessage("No se pudo añadir", "Ya existe una app con esa dirección.")
            return
        }
        clearSearch()
        onChanged()
    }

    private func clearSearch() {
        query = ""
        searchController.searchBar.text = ""
        refresh()
    }
}
