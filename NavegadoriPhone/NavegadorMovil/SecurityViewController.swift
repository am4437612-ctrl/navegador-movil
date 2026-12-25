import UIKit

/// Seguridad: bloqueo de rastreadores, HTTPS obligatorio, DNT/GPC y lista propia.
final class SecurityViewController: PanelTableViewController {
    private let store: BrowserStore
    private let onChanged: () -> Void

    init(store: BrowserStore, onChanged: @escaping () -> Void) {
        self.store = store
        self.onChanged = onChanged
        super.init()
    }

    required init?(coder: NSCoder) { fatalError("init(coder:) no implementado") }

    override func viewDidLoad() {
        super.viewDidLoad()
        title = "Seguridad y permisos"
        navigationItem.leftBarButtonItem = UIBarButtonItem(barButtonSystemItem: .add, target: self, action: #selector(addDomainTapped))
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

    private func toggleCell(title: String, subtitle: String, keyPath: WritableKeyPath<BrowserSettings, Bool>) -> UITableViewCell {
        let isOn = store.settings[keyPath: keyPath]
        return switchCell(title: title, subtitle: subtitle, isOn: isOn) { [weak self] value in
            guard let self = self else { return }
            self.store.updateSettings { $0[keyPath: keyPath] = value }
            self.refresh()
            self.onChanged()
        }
    }

    // MARK: - Tabla

    override func numberOfSections(in tableView: UITableView) -> Int { 2 }

    override func tableView(_ tableView: UITableView, numberOfRowsInSection section: Int) -> Int {
        section == 0 ? 3 : store.settings.blocklist.count
    }

    override func tableView(_ tableView: UITableView, titleForHeaderInSection section: Int) -> String? {
        section == 0 ? "Protección" : "Lista personalizada"
    }

    override func tableView(_ tableView: UITableView, titleForFooterInSection section: Int) -> String? {
        if section == 0 {
            return "El bloqueo usa listas de contenido de WebKit con \(Security.trackerDomains.count) dominios de anuncios, analítica y rastreadores. "
                + "HTTPS obligatorio convierte las direcciones http:// en https:// (no afecta a localhost, IPs ni dominios locales). "
                + "DNT y GPC piden a las webs que no te rastreen mediante las señales navigator.doNotTrack y navigator.globalPrivacyControl."
        }
        if store.settings.blocklist.isEmpty {
            return "No hay dominios personalizados. Pulsa + para añadir uno (por ejemplo, ejemplo.com). Se bloquearán el dominio y sus subdominios."
        }
        return "Desliza un dominio a la izquierda para quitarlo. Se bloquean el dominio y todos sus subdominios."
    }

    override func tableView(_ tableView: UITableView, cellForRowAt indexPath: IndexPath) -> UITableViewCell {
        if indexPath.section == 0 {
            switch indexPath.row {
            case 0:
                return toggleCell(
                    title: "Bloquear rastreadores y anuncios",
                    subtitle: "Lista integrada de \(Security.trackerDomains.count) dominios",
                    keyPath: \.blockTrackers
                )
            case 1:
                return toggleCell(
                    title: "HTTPS obligatorio",
                    subtitle: "Convierte http:// en https:// siempre que se puede",
                    keyPath: \.httpsOnly
                )
            default:
                return toggleCell(
                    title: "Do Not Track y GPC",
                    subtitle: "Envía señales de privacidad a las webs",
                    keyPath: \.sendDnt
                )
            }
        }
        let domain = store.settings.blocklist[indexPath.row]
        return makeCell(title: domain, subtitle: "Bloqueado por ti", symbol: "nosign")
    }

    override func tableView(_ tableView: UITableView, trailingSwipeActionsConfigurationForRowAt indexPath: IndexPath) -> UISwipeActionsConfiguration? {
        guard indexPath.section == 1 else { return nil }
        let domain = store.settings.blocklist[indexPath.row]
        let action = UIContextualAction(style: .destructive, title: "Quitar") { [weak self] _, _, completion in
            guard let self = self else { completion(false); return }
            self.store.updateSettings { settings in
                settings.blocklist.removeAll { $0 == domain }
            }
            self.refresh()
            self.onChanged()
            completion(true)
        }
        return UISwipeActionsConfiguration(actions: [action])
    }

    // MARK: - Añadir dominio

    @objc private func addDomainTapped() {
        let alert = UIAlertController(
            title: "Añadir dominio",
            message: "Escribe el dominio que quieres bloquear (por ejemplo, ejemplo.com).",
            preferredStyle: .alert
        )
        alert.addTextField { field in
            field.placeholder = "ejemplo.com"
            field.keyboardType = .URL
            field.autocapitalizationType = .none
            field.autocorrectionType = .no
        }
        alert.addAction(UIAlertAction(title: "Cancelar", style: .cancel))
        alert.addAction(UIAlertAction(title: "Bloquear", style: .default) { [weak self, weak alert] _ in
            guard let self = self else { return }
            let raw = alert?.textFields?.first?.text ?? ""
            guard let domain = Security.normalizeDomain(raw) else {
                self.showMessage("Dominio no válido", "Introduce un dominio válido (por ejemplo, ejemplo.com).")
                return
            }
            if self.store.settings.blocklist.contains(domain) {
                self.showMessage("Ya está bloqueado", "«\(domain)» ya está en tu lista personalizada.")
                return
            }
            self.store.updateSettings { $0.blocklist.append(domain) }
            self.refresh()
            self.onChanged()
        })
        present(alert, animated: true)
    }
}
