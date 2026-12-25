import UIKit

/// Ajustes del navegador: búsqueda, inicio, tema, privacidad y datos.
final class SettingsViewController: PanelTableViewController {
    private let store: BrowserStore
    private let onSettingsChanged: () -> Void
    private let onSecurityChanged: () -> Void
    private let onClearData: () -> Void
    private let onHistoryCleared: () -> Void
    private let sectionTitles = ["Navegación", "Apariencia", "Privacidad y seguridad", "Acerca de"]

    init(store: BrowserStore, onSettingsChanged: @escaping () -> Void, onSecurityChanged: @escaping () -> Void,
         onClearData: @escaping () -> Void, onHistoryCleared: @escaping () -> Void) {
        self.store = store
        self.onSettingsChanged = onSettingsChanged
        self.onSecurityChanged = onSecurityChanged
        self.onClearData = onClearData
        self.onHistoryCleared = onHistoryCleared
        super.init()
    }

    required init?(coder: NSCoder) { fatalError("init(coder:) no implementado") }

    override func viewDidLoad() {
        super.viewDidLoad()
        title = "Ajustes"
        refresh()
    }

    override func viewWillAppear(_ animated: Bool) {
        super.viewWillAppear(animated)
        refresh()
    }

    private func refresh() {
        setEmptyMessage(nil)
        tableView.reloadData()
    }

    private var themeName: String {
        switch store.settings.theme {
        case "light": return "Claro"
        case "dark": return "Oscuro"
        default: return "Sistema"
        }
    }

    // MARK: - Tabla

    override func numberOfSections(in tableView: UITableView) -> Int { sectionTitles.count }

    override func tableView(_ tableView: UITableView, numberOfRowsInSection section: Int) -> Int {
        switch section {
        case 0: return 3
        case 1: return 1
        case 2: return 4
        default: return 3
        }
    }

    override func tableView(_ tableView: UITableView, titleForHeaderInSection section: Int) -> String? {
        sectionTitles[section]
    }

    override func tableView(_ tableView: UITableView, titleForFooterInSection section: Int) -> String? {
        switch section {
        case 0:
            return "El motor de búsqueda se usa cuando escribes palabras o frases en la barra de direcciones."
        case 2:
            return "El historial, las cookies y la caché se guardan solo en este dispositivo. "
                + "«Borrar datos al salir» vacía cookies, caché y datos locales al pasar la app a segundo plano o cerrarla."
        case 3:
            return "¿Quieres escribirme al privado? Mi correo es \(CommentMail.contactEmail). "
                + "Los comentarios guardados se quedan solo en este dispositivo hasta que los envíes."
        default:
            return nil
        }
    }

    override func tableView(_ tableView: UITableView, cellForRowAt indexPath: IndexPath) -> UITableViewCell {
        switch (indexPath.section, indexPath.row) {
        case (0, 0):
            return makeCell(title: "Motor de búsqueda", subtitle: store.searchEngine.name,
                            accessory: .disclosureIndicator, symbol: "magnifyingglass")
        case (0, 1):
            let home = store.settings.homepage == "start" ? "Página de inicio" : UrlUtils.prettyURL(store.settings.homepage)
            return makeCell(title: "Página de inicio", subtitle: home,
                            accessory: .disclosureIndicator, symbol: "house")
        case (0, 2):
            return switchCell(
                title: "Sitios de escritorio",
                subtitle: "Pide las versiones de escritorio de las webs",
                isOn: store.settings.desktopSites
            ) { [weak self] value in
                guard let self = self else { return }
                self.store.updateSettings { $0.desktopSites = value }
                self.refresh()
                self.onSettingsChanged()
            }
        case (1, 0):
            return makeCell(title: "Tema", subtitle: themeName,
                            accessory: .disclosureIndicator, symbol: "circle.lefthalf.filled")
        case (2, 0):
            return switchCell(
                title: "Borrar datos al salir",
                subtitle: "Borra cookies, caché y datos locales al salir",
                isOn: store.settings.clearOnExit
            ) { [weak self] value in
                guard let self = self else { return }
                self.store.updateSettings { $0.clearOnExit = value }
                self.refresh()
                self.onSettingsChanged()
            }
        case (2, 1):
            return makeCell(title: "Seguridad y permisos", subtitle: "Rastreadores, HTTPS y DNT/GPC",
                            accessory: .disclosureIndicator, symbol: "shield.lefthalf.filled")
        case (2, 2):
            return makeCell(title: "Borrar historial",
                            subtitle: store.history.isEmpty ? "No hay páginas" : "\(store.history.count) páginas",
                            symbol: "clock")
        case (2, 3):
            return makeCell(title: "Borrar caché y cookies", subtitle: "Cierra la sesión de las webs",
                            symbol: "trash")
        case (3, 0):
            return makeCell(title: "Versión", subtitle: "1.2.0", symbol: "info.circle")
        case (3, 1):
            return makeCell(title: "Comentarios y sugerencias", subtitle: "Escríbeme al privado: \(CommentMail.contactEmail)",
                            accessory: .disclosureIndicator, symbol: "envelope")
        default:
            return makeCell(title: "Aplicación", subtitle: "Navegador Móvil para iPhone", symbol: "globe")
        }
    }

    override func tableView(_ tableView: UITableView, didSelectRowAt indexPath: IndexPath) {
        tableView.deselectRow(at: indexPath, animated: true)
        switch (indexPath.section, indexPath.row) {
        case (0, 0):
            pickSearchEngine()
        case (0, 1):
            editHomepage()
        case (1, 0):
            pickTheme()
        case (2, 1):
            let panel = SecurityViewController(store: store) { [weak self] in self?.onSecurityChanged() }
            navigationController?.pushViewController(panel, animated: true)
        case (2, 2):
            confirmClearHistory()
        case (2, 3):
            confirmClearData()
        case (3, 1):
            navigationController?.pushViewController(CommentsViewController(store: store), animated: true)
        default:
            break
        }
    }

    // MARK: - Selectores

    private func presentSheet(_ sheet: UIAlertController, from indexPath: IndexPath) {
        if let pop = sheet.popoverPresentationController, let cell = tableView.cellForRow(at: indexPath) {
            pop.sourceView = cell
            pop.sourceRect = cell.bounds
        }
        present(sheet, animated: true)
    }

    private func pickSearchEngine() {
        let sheet = UIAlertController(title: "Motor de búsqueda", message: nil, preferredStyle: .actionSheet)
        for engine in SearchEngine.allCases {
            let mark = engine.rawValue == store.settings.searchEngine ? " ✓" : ""
            sheet.addAction(UIAlertAction(title: engine.name + mark, style: .default) { [weak self] _ in
                guard let self = self else { return }
                self.store.updateSettings { $0.searchEngine = engine.rawValue }
                self.refresh()
                self.onSettingsChanged()
            })
        }
        sheet.addAction(UIAlertAction(title: "Cancelar", style: .cancel))
        presentSheet(sheet, from: IndexPath(row: 0, section: 0))
    }

    private func pickTheme() {
        let sheet = UIAlertController(title: "Tema", message: nil, preferredStyle: .actionSheet)
        let options = [("system", "Sistema"), ("light", "Claro"), ("dark", "Oscuro")]
        for (value, label) in options {
            let mark = store.settings.theme == value ? " ✓" : ""
            sheet.addAction(UIAlertAction(title: label + mark, style: .default) { [weak self] _ in
                guard let self = self else { return }
                self.store.updateSettings { $0.theme = value }
                self.refresh()
                self.onSettingsChanged()
            })
        }
        sheet.addAction(UIAlertAction(title: "Cancelar", style: .cancel))
        presentSheet(sheet, from: IndexPath(row: 0, section: 1))
    }

    private func editHomepage() {
        let current = store.settings.homepage == "start" ? "inicio" : store.settings.homepage
        let alert = UIAlertController(
            title: "Página de inicio",
            message: "Escribe «inicio» para usar la página integrada o una dirección web (por ejemplo, https://ejemplo.com).",
            preferredStyle: .alert
        )
        alert.addTextField { field in
            field.text = current
            field.placeholder = "inicio o https://..."
            field.keyboardType = .URL
            field.autocapitalizationType = .none
            field.autocorrectionType = .no
        }
        alert.addAction(UIAlertAction(title: "Cancelar", style: .cancel))
        alert.addAction(UIAlertAction(title: "Guardar", style: .default) { [weak self, weak alert] _ in
            guard let self = self else { return }
            let raw = alert?.textFields?.first?.text ?? ""
            guard let parsed = UrlUtils.normalizeHomepage(raw) else {
                self.showMessage("Dirección no válida", "Introduce una dirección válida (por ejemplo, https://ejemplo.com) o «inicio».")
                return
            }
            self.store.updateSettings { $0.homepage = parsed }
            self.refresh()
            self.onSettingsChanged()
        })
        present(alert, animated: true)
    }

    // MARK: - Borrado de datos

    private func confirmClearHistory() {
        confirmAction(
            title: "Borrar historial",
            message: "Se borrarán todas las páginas visitadas. Los marcadores, las apps y los ajustes se conservan.",
            actionTitle: "Borrar"
        ) { [weak self] in
            guard let self = self else { return }
            self.store.clearHistory()
            self.refresh()
            self.onHistoryCleared()
        }
    }

    private func confirmClearData() {
        confirmAction(
            title: "Borrar caché y cookies",
            message: "Se cerrarán las sesiones abiertas en las webs y se vaciará la caché. Los marcadores, el historial y los ajustes se conservan.",
            actionTitle: "Borrar"
        ) { [weak self] in
            guard let self = self else { return }
            self.onClearData()
            self.showMessage("Datos borrados", "Se han borrado la caché y las cookies del navegador.")
        }
    }
}
