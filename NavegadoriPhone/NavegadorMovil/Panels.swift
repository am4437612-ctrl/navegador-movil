import UIKit
import WebKit
import QuartzCore

enum Formatted {
    static let formatter: DateFormatter = {
        let f = DateFormatter()
        f.locale = Locale(identifier: "es_ES")
        f.dateStyle = .medium
        f.timeStyle = .short
        return f
    }()

    static func date(_ date: Date) -> String { formatter.string(from: date) }
}

enum AppIconRenderer {
    static func color(hex: String) -> UIColor {
        let clean = hex.replacingOccurrences(of: "#", with: "")
        let value = UInt64(clean, radix: 16) ?? 0x3566F0
        return UIColor(red: CGFloat((value >> 16) & 0xff) / 255,
                       green: CGFloat((value >> 8) & 0xff) / 255,
                       blue: CGFloat(value & 0xff) / 255, alpha: 1)
    }

    static func image(glyph: String, colorHex: String, size: CGFloat = 30) -> UIImage {
        let renderer = UIGraphicsImageRenderer(size: CGSize(width: size, height: size))
        return renderer.image { _ in
            color(hex: colorHex).setFill()
            UIBezierPath(roundedRect: CGRect(x: 0, y: 0, width: size, height: size), cornerRadius: size * 0.28).fill()
            let attrs: [NSAttributedString.Key: Any] = [
                .font: UIFont.systemFont(ofSize: size * 0.4, weight: .bold),
                .foregroundColor: UIColor.white
            ]
            let text = glyph as NSString
            let textSize = text.size(withAttributes: attrs)
            text.draw(in: CGRect(x: (size - textSize.width) / 2, y: (size - textSize.height) / 2,
                                 width: textSize.width, height: textSize.height), withAttributes: attrs)
        }
    }
}

class PanelTableViewController: UITableViewController {
    init() {
        super.init(style: .insetGrouped)
    }

    required init?(coder: NSCoder) {
        fatalError("init(coder:) no implementado")
    }

    override func viewDidLoad() {
        super.viewDidLoad()
        view.backgroundColor = .systemGroupedBackground
        navigationItem.rightBarButtonItem = UIBarButtonItem(title: "Listo", style: .done, target: self, action: #selector(closePanel))
    }

    @objc func closePanel() {
        dismiss(animated: true)
    }

    func makeCell(title: String, subtitle: String? = nil, accessory: UITableViewCell.AccessoryType = .none,
                  symbol: String? = nil) -> UITableViewCell {
        let cell = UITableViewCell(style: .subtitle, reuseIdentifier: nil)
        var config = UIListContentConfiguration.subtitleCell()
        config.text = title
        config.secondaryText = subtitle
        if let symbol = symbol {
            config.image = UIImage(systemName: symbol)
            config.imageProperties.tintColor = .secondaryLabel
        }
        cell.contentConfiguration = config
        cell.accessoryType = accessory
        cell.accessoryView = nil
        return cell
    }

    func switchCell(title: String, subtitle: String? = nil, isOn: Bool, onChange: @escaping (Bool) -> Void) -> UITableViewCell {
        let cell = makeCell(title: title, subtitle: subtitle)
        let sw = UISwitch()
        sw.isOn = isOn
        sw.addAction(UIAction { [weak sw] _ in onChange(sw?.isOn ?? false) }, for: .valueChanged)
        cell.accessoryView = sw
        cell.selectionStyle = .none
        return cell
    }

    func setEmptyMessage(_ message: String?) {
        guard let message = message else {
            tableView.backgroundView = nil
            return
        }
        let container = UIView()
        let label = UILabel()
        label.text = message
        label.numberOfLines = 0
        label.textAlignment = .center
        label.textColor = .secondaryLabel
        label.font = .systemFont(ofSize: 15)
        label.translatesAutoresizingMaskIntoConstraints = false
        container.addSubview(label)
        NSLayoutConstraint.activate([
            label.centerYAnchor.constraint(equalTo: container.centerYAnchor, constant: -30),
            label.leadingAnchor.constraint(equalTo: container.leadingAnchor, constant: 28),
            label.trailingAnchor.constraint(equalTo: container.trailingAnchor, constant: -28)
        ])
        tableView.backgroundView = container
    }

    func showMessage(_ title: String, _ message: String) {
        // Pequeño retardo para que el aviso anterior termine de cerrarse antes de mostrar otro.
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.3) { [weak self] in
            guard let self = self, self.view.window != nil else { return }
            let alert = UIAlertController(title: title, message: message, preferredStyle: .alert)
            alert.addAction(UIAlertAction(title: "Aceptar", style: .default))
            self.present(alert, animated: true)
        }
    }

    func confirmAction(title: String, message: String, actionTitle: String, destructive: Bool = true,
                       onConfirm: @escaping () -> Void) {
        let alert = UIAlertController(title: title, message: message, preferredStyle: .alert)
        alert.addAction(UIAlertAction(title: "Cancelar", style: .cancel))
        alert.addAction(UIAlertAction(title: actionTitle, style: destructive ? .destructive : .default) { _ in
            onConfirm()
        })
        present(alert, animated: true)
    }
}

final class TabsViewController: PanelTableViewController {
    private var tabs: [BrowserTab]
    private let activeWebView: WKWebView?
    private let onSelect: (WKWebView) -> Void
    private let onClose: (WKWebView) -> Void
    private let onNew: (Bool) -> Void

    init(tabs: [BrowserTab], activeWebView: WKWebView?, onSelect: @escaping (WKWebView) -> Void,
         onClose: @escaping (WKWebView) -> Void, onNew: @escaping (Bool) -> Void) {
        self.tabs = tabs
        self.activeWebView = activeWebView
        self.onSelect = onSelect
        self.onClose = onClose
        self.onNew = onNew
        super.init()
    }

    required init?(coder: NSCoder) { fatalError("init(coder:) no implementado") }

    override func viewDidLoad() {
        super.viewDidLoad()
        title = "Pestañas"
        tableView.reloadData()
    }

    override func numberOfSections(in tableView: UITableView) -> Int { 2 }

    override func tableView(_ tableView: UITableView, numberOfRowsInSection section: Int) -> Int {
        section == 0 ? tabs.count : 2
    }

    override func tableView(_ tableView: UITableView, titleForHeaderInSection section: Int) -> String? {
        section == 0 ? "Abiertas" : nil
    }

    override func tableView(_ tableView: UITableView, cellForRowAt indexPath: IndexPath) -> UITableViewCell {
        if indexPath.section == 1 {
            let isPrivate = indexPath.row == 1
            return makeCell(title: isPrivate ? "Nueva pestaña privada" : "Nueva pestaña",
                            subtitle: isPrivate ? "Sin historial; cookies temporales" : nil,
                            symbol: isPrivate ? "eye.slash" : "plus")
        }
        let tab = tabs[indexPath.row]
        let active = activeWebView != nil && tab.webView === activeWebView
        let cell = makeCell(title: tab.displayTitle, subtitle: tab.displaySubtitle,
                            symbol: active ? "checkmark.circle.fill" : (tab.isPrivate ? "eye.slash" : "square"))
        let close = UIButton(type: .system)
        close.setImage(UIImage(systemName: "xmark.circle.fill"), for: .normal)
        close.tintColor = .secondaryLabel
        close.frame = CGRect(x: 0, y: 0, width: 30, height: 30)
        close.accessibilityLabel = "Cerrar pestaña"
        close.addAction(UIAction { [weak self] _ in self?.closeTab(tab) }, for: .touchUpInside)
        cell.accessoryView = close
        return cell
    }

    override func tableView(_ tableView: UITableView, didSelectRowAt indexPath: IndexPath) {
        tableView.deselectRow(at: indexPath, animated: true)
        if indexPath.section == 1 {
            let isPrivate = indexPath.row == 1
            let handler = onNew
            dismiss(animated: true) { handler(isPrivate) }
            return
        }
        let webView = tabs[indexPath.row].webView
        let handler = onSelect
        dismiss(animated: true) { handler(webView) }
    }

    private func closeTab(_ tab: BrowserTab) {
        onClose(tab.webView)
        tabs.removeAll { $0 === tab }
        if tabs.isEmpty {
            dismiss(animated: true)
        } else {
            tableView.reloadData()
        }
    }
}

final class HistoryViewController: PanelTableViewController {
    private let store: BrowserStore
    private let onOpen: (String) -> Void
    private let onHistoryCleared: () -> Void

    init(store: BrowserStore, onOpen: @escaping (String) -> Void, onHistoryCleared: @escaping () -> Void) {
        self.store = store
        self.onOpen = onOpen
        self.onHistoryCleared = onHistoryCleared
        super.init()
    }

    required init?(coder: NSCoder) { fatalError("init(coder:) no implementado") }

    override func viewDidLoad() {
        super.viewDidLoad()
        title = "Historial"
        navigationItem.leftBarButtonItem = UIBarButtonItem(title: "Borrar todo", style: .plain, target: self, action: #selector(confirmClear))
        refresh()
    }

    private func refresh() {
        setEmptyMessage(store.history.isEmpty ? "No hay páginas en el historial." : nil)
        navigationItem.leftBarButtonItem?.isEnabled = !store.history.isEmpty
        tableView.reloadData()
    }

    @objc private func confirmClear() {
        let alert = UIAlertController(title: "Borrar historial", message: "Se borrarán todas las páginas visitadas. Los marcadores, las apps y los ajustes se conservan.", preferredStyle: .alert)
        alert.addAction(UIAlertAction(title: "Cancelar", style: .cancel))
        alert.addAction(UIAlertAction(title: "Borrar", style: .destructive) { [weak self] _ in
            self?.store.clearHistory()
            self?.onHistoryCleared()
            self?.refresh()
        })
        present(alert, animated: true)
    }

    override func tableView(_ tableView: UITableView, numberOfRowsInSection section: Int) -> Int {
        store.history.count
    }

    override func tableView(_ tableView: UITableView, cellForRowAt indexPath: IndexPath) -> UITableViewCell {
        let entry = store.history[indexPath.row]
        let title = entry.title.isEmpty ? UrlUtils.prettyURL(entry.url) : entry.title
        return makeCell(title: title, subtitle: "\(UrlUtils.prettyURL(entry.url)) · \(Formatted.date(entry.date))", symbol: "clock")
    }

    override func tableView(_ tableView: UITableView, didSelectRowAt indexPath: IndexPath) {
        tableView.deselectRow(at: indexPath, animated: true)
        let url = store.history[indexPath.row].url
        let handler = onOpen
        dismiss(animated: true) { handler(url) }
    }
}

final class BookmarksViewController: PanelTableViewController {
    private let store: BrowserStore
    private let onOpen: (String) -> Void

    init(store: BrowserStore, onOpen: @escaping (String) -> Void) {
        self.store = store
        self.onOpen = onOpen
        super.init()
    }

    required init?(coder: NSCoder) { fatalError("init(coder:) no implementado") }

    override func viewDidLoad() {
        super.viewDidLoad()
        title = "Marcadores"
        navigationItem.leftBarButtonItem = UIBarButtonItem(title: "Borrar todo", style: .plain, target: self, action: #selector(confirmClear))
        refresh()
    }

    private func refresh() {
        setEmptyMessage(store.bookmarks.isEmpty ? "No tienes marcadores.\nUsa la estrella de la barra superior para añadir la página actual." : nil)
        navigationItem.leftBarButtonItem?.isEnabled = !store.bookmarks.isEmpty
        tableView.reloadData()
    }

    @objc private func confirmClear() {
        let alert = UIAlertController(title: "Borrar marcadores", message: "Se quitarán todos los marcadores guardados.", preferredStyle: .alert)
        alert.addAction(UIAlertAction(title: "Cancelar", style: .cancel))
        alert.addAction(UIAlertAction(title: "Borrar", style: .destructive) { [weak self] _ in
            self?.store.clearBookmarks()
            self?.refresh()
        })
        present(alert, animated: true)
    }

    override func tableView(_ tableView: UITableView, numberOfRowsInSection section: Int) -> Int {
        store.bookmarks.count
    }

    override func tableView(_ tableView: UITableView, cellForRowAt indexPath: IndexPath) -> UITableViewCell {
        let entry = store.bookmarks[indexPath.row]
        let title = entry.title.isEmpty ? UrlUtils.prettyURL(entry.url) : entry.title
        return makeCell(title: title, subtitle: UrlUtils.prettyURL(entry.url), symbol: "star.fill")
    }

    override func tableView(_ tableView: UITableView, didSelectRowAt indexPath: IndexPath) {
        tableView.deselectRow(at: indexPath, animated: true)
        let url = store.bookmarks[indexPath.row].url
        let handler = onOpen
        dismiss(animated: true) { handler(url) }
    }

    override func tableView(_ tableView: UITableView, trailingSwipeActionsConfigurationForRowAt indexPath: IndexPath) -> UISwipeActionsConfiguration? {
        let action = UIContextualAction(style: .destructive, title: "Quitar") { [weak self] _, _, completion in
            guard let self = self else { completion(false); return }
            self.store.removeBookmark(url: self.store.bookmarks[indexPath.row].url)
            self.refresh()
            completion(true)
        }
        return UISwipeActionsConfiguration(actions: [action])
    }
}

final class DownloadsViewController: PanelTableViewController {
    private var files: [URL] = []

    override init() {
        super.init()
    }

    required init?(coder: NSCoder) { fatalError("init(coder:) no implementado") }

    override func viewDidLoad() {
        super.viewDidLoad()
        title = "Descargas"
        refresh()
    }

    private func refresh() {
        files = DownloadFiles.files()
        setEmptyMessage(files.isEmpty ? "No hay descargas.\nLos archivos descargados se guardan en la carpeta «Descargas» de la app y también aparecen en la app Archivos." : nil)
        tableView.reloadData()
    }

    override func tableView(_ tableView: UITableView, numberOfRowsInSection section: Int) -> Int {
        files.count
    }

    override func tableView(_ tableView: UITableView, cellForRowAt indexPath: IndexPath) -> UITableViewCell {
        let url = files[indexPath.row]
        let values = try? url.resourceValues(forKeys: [.fileSizeKey, .contentModificationDateKey])
        let size = ByteCountFormatter.string(fromByteCount: Int64(values?.fileSize ?? 0), countStyle: .file)
        var details = size
        if let date = values?.contentModificationDate { details += " · \(Formatted.date(date))" }
        return makeCell(title: url.lastPathComponent, subtitle: details, symbol: "arrow.down.circle")
    }

    override func tableView(_ tableView: UITableView, didSelectRowAt indexPath: IndexPath) {
        tableView.deselectRow(at: indexPath, animated: true)
        let url = files[indexPath.row]
        let activity = UIActivityViewController(activityItems: [url], applicationActivities: nil)
        if let pop = activity.popoverPresentationController {
            if let cell = tableView.cellForRow(at: indexPath) {
                pop.sourceView = cell
                pop.sourceRect = cell.bounds
            } else {
                pop.sourceView = tableView
                pop.sourceRect = tableView.bounds
            }
        }
        present(activity, animated: true)
    }

    override func tableView(_ tableView: UITableView, trailingSwipeActionsConfigurationForRowAt indexPath: IndexPath) -> UISwipeActionsConfiguration? {
        let action = UIContextualAction(style: .destructive, title: "Eliminar") { [weak self] _, _, completion in
            guard let self = self else { completion(false); return }
            try? FileManager.default.removeItem(at: self.files[indexPath.row])
            self.refresh()
            completion(true)
        }
        return UISwipeActionsConfiguration(actions: [action])
    }
}

// MARK: - Comentarios y sugerencias

/// Utilidades de correo para el panel Comentarios (mismo criterio que la app de PC).
enum CommentMail {
    static let contactEmail = "am4437612@gmail.com"
    static let officialSite = "navegador-movil.beacon.host"
    static let appVersion = "1.2.0"
    static let kinds = ["Sugerencia", "Error", "Pregunta", "Felicitación", "Otro"]
    static let maxLength = 2000

    private static let queryAllowed: CharacterSet = {
        var set = CharacterSet.urlQueryAllowed
        set.remove(charactersIn: "&=?+#")
        return set
    }()

    static func subject(kind: String, message: String) -> String {
        let summary = message.split(whereSeparator: { $0.isWhitespace }).joined(separator: " ")
        let base = "[Navegador Móvil] \(kind)"
        if summary.isEmpty { return base }
        let short = summary.count > 48
            ? String(summary.prefix(47)).trimmingCharacters(in: .whitespaces) + "…"
            : summary
        return "\(base): \(short)"
    }

    static func body(message: String, contact: String) -> String {
        let cleanMessage = message.trimmingCharacters(in: .whitespacesAndNewlines)
        let cleanContact = contact.trimmingCharacters(in: .whitespacesAndNewlines)
        var parts = [cleanMessage]
        if !cleanContact.isEmpty { parts.append("Contacto para responderte: \(cleanContact)") }
        parts.append("—\nEnviado desde Navegador Móvil \(appVersion) (iPhone)")
        return parts.joined(separator: "\n\n")
    }

    private static func encoded(_ text: String) -> String {
        text.addingPercentEncoding(withAllowedCharacters: queryAllowed) ?? text
    }

    static func mailtoURL(kind: String, message: String, contact: String) -> URL? {
        let subjectValue = encoded(subject(kind: kind, message: message))
        let bodyValue = encoded(body(message: message, contact: contact))
        return URL(string: "mailto:\(contactEmail)?subject=\(subjectValue)&body=\(bodyValue)")
    }

    static func genericMailtoURL() -> URL? {
        let subjectValue = encoded("[Navegador Móvil] Contacto")
        let bodyValue = encoded("Hola:\n\n\n—\nEnviado desde Navegador Móvil \(appVersion) (iPhone)")
        return URL(string: "mailto:\(contactEmail)?subject=\(subjectValue)&body=\(bodyValue)")
    }

    static func emailText(kind: String, message: String, contact: String) -> String {
        return "Para: \(contactEmail)\nAsunto: \(subject(kind: kind, message: message))\n\n\(body(message: message, contact: contact))"
    }
}

final class GradientView: UIView {
    override class var layerClass: AnyClass { CAGradientLayer.self }
    var gradientLayer: CAGradientLayer { layer as! CAGradientLayer }
}

/// Panel «Comentarios y sugerencias»: contacto privado por correo y comentarios locales.
final class CommentsViewController: UIViewController, UITextViewDelegate, UITextFieldDelegate {
    private let store: BrowserStore
    private let scrollView = UIScrollView()
    private let stack = UIStackView()
    private let messageView = UITextView()
    private let messagePlaceholder = UILabel()
    private let counterLabel = UILabel()
    private let contactField = UITextField()
    private let errorLabel = UILabel()
    private let kindButton = UIButton(type: .system)
    private var selectedKind = CommentMail.kinds[0]
    private let savedHeaderCount = UILabel()
    private let clearButton = UIButton(type: .system)
    private let savedStack = UIStackView()
    private let toastView = UIView()
    private let toastLabel = UILabel()
    private var toastWorkItem: DispatchWorkItem?

    init(store: BrowserStore) {
        self.store = store
        super.init(nibName: nil, bundle: nil)
    }

    required init?(coder: NSCoder) { fatalError("init(coder:) no implementado") }

    override func viewDidLoad() {
        super.viewDidLoad()
        title = "Comentarios"
        view.backgroundColor = .systemGroupedBackground
        if navigationController?.viewControllers.first === self {
            navigationItem.rightBarButtonItem = UIBarButtonItem(title: "Listo", style: .done,
                                                                 target: self, action: #selector(closePanel))
        }
        setupScroll()
        stack.addArrangedSubview(makeContactCard())
        stack.addArrangedSubview(makeSectionLabel("ESCRIBE TU COMENTARIO"))
        stack.addArrangedSubview(makeFormCard())
        stack.addArrangedSubview(makeSavedHeader())
        savedStack.axis = .vertical
        savedStack.spacing = 10
        stack.addArrangedSubview(savedStack)
        setupToast()
        refreshComments()
    }

    @objc private func closePanel() {
        dismiss(animated: true)
    }

    // MARK: - Estructura

    private func setupScroll() {
        scrollView.translatesAutoresizingMaskIntoConstraints = false
        scrollView.keyboardDismissMode = .interactive
        scrollView.alwaysBounceVertical = true
        view.addSubview(scrollView)
        stack.axis = .vertical
        stack.spacing = 12
        stack.translatesAutoresizingMaskIntoConstraints = false
        scrollView.addSubview(stack)
        NSLayoutConstraint.activate([
            scrollView.topAnchor.constraint(equalTo: view.safeAreaLayoutGuide.topAnchor),
            scrollView.leadingAnchor.constraint(equalTo: view.leadingAnchor),
            scrollView.trailingAnchor.constraint(equalTo: view.trailingAnchor),
            scrollView.bottomAnchor.constraint(equalTo: view.bottomAnchor),
            stack.topAnchor.constraint(equalTo: scrollView.contentLayoutGuide.topAnchor, constant: 14),
            stack.leadingAnchor.constraint(equalTo: scrollView.contentLayoutGuide.leadingAnchor, constant: 16),
            stack.trailingAnchor.constraint(equalTo: scrollView.contentLayoutGuide.trailingAnchor, constant: -16),
            stack.bottomAnchor.constraint(equalTo: scrollView.contentLayoutGuide.bottomAnchor, constant: -28),
            stack.widthAnchor.constraint(equalTo: scrollView.frameLayoutGuide.widthAnchor, constant: -32)
        ])
    }

    private func setupToast() {
        toastView.translatesAutoresizingMaskIntoConstraints = false
        toastView.backgroundColor = UIColor(white: 0.08, alpha: 0.95)
        toastView.layer.cornerRadius = 14
        toastView.clipsToBounds = true
        toastView.alpha = 0
        toastView.isHidden = true
        toastView.isUserInteractionEnabled = false
        toastLabel.translatesAutoresizingMaskIntoConstraints = false
        toastLabel.textColor = .white
        toastLabel.font = .systemFont(ofSize: 13, weight: .medium)
        toastLabel.numberOfLines = 0
        toastLabel.textAlignment = .center
        toastView.addSubview(toastLabel)
        view.addSubview(toastView)
        NSLayoutConstraint.activate([
            toastLabel.topAnchor.constraint(equalTo: toastView.topAnchor, constant: 10),
            toastLabel.leadingAnchor.constraint(equalTo: toastView.leadingAnchor, constant: 14),
            toastLabel.trailingAnchor.constraint(equalTo: toastView.trailingAnchor, constant: -14),
            toastLabel.bottomAnchor.constraint(equalTo: toastView.bottomAnchor, constant: -10),
            toastView.leadingAnchor.constraint(greaterThanOrEqualTo: view.leadingAnchor, constant: 16),
            toastView.trailingAnchor.constraint(lessThanOrEqualTo: view.trailingAnchor, constant: -16),
            toastView.centerXAnchor.constraint(equalTo: view.centerXAnchor),
            toastView.bottomAnchor.constraint(equalTo: view.safeAreaLayoutGuide.bottomAnchor, constant: -14)
        ])
    }

    private func showToast(_ text: String) {
        toastWorkItem?.cancel()
        toastLabel.text = text
        toastView.isHidden = false
        UIView.animate(withDuration: 0.2) { self.toastView.alpha = 1 }
        let work = DispatchWorkItem { [weak self] in
            UIView.animate(withDuration: 0.25, animations: { self?.toastView.alpha = 0 },
                           completion: { _ in self?.toastView.isHidden = true })
        }
        toastWorkItem = work
        DispatchQueue.main.asyncAfter(deadline: .now() + 3.0, execute: work)
    }

    private func makeSectionLabel(_ text: String) -> UILabel {
        let label = UILabel()
        label.text = text
        label.font = .systemFont(ofSize: 11, weight: .bold)
        label.textColor = .secondaryLabel
        label.accessibilityTraits = .header
        return label
    }

    private func makeCard() -> (UIView, UIStackView) {
        let card = UIView()
        card.backgroundColor = .secondarySystemGroupedBackground
        card.layer.cornerRadius = 18
        let inner = UIStackView()
        inner.axis = .vertical
        inner.spacing = 10
        inner.translatesAutoresizingMaskIntoConstraints = false
        card.addSubview(inner)
        NSLayoutConstraint.activate([
            inner.topAnchor.constraint(equalTo: card.topAnchor, constant: 14),
            inner.leadingAnchor.constraint(equalTo: card.leadingAnchor, constant: 14),
            inner.trailingAnchor.constraint(equalTo: card.trailingAnchor, constant: -14),
            inner.bottomAnchor.constraint(equalTo: card.bottomAnchor, constant: -14)
        ])
        return (card, inner)
    }

    private func makeFilledButton(_ title: String, background: UIColor, foreground: UIColor = .white,
                                  action: @escaping () -> Void) -> UIButton {
        var config = UIButton.Configuration.filled()
        config.title = title
        config.baseBackgroundColor = background
        config.baseForegroundColor = foreground
        config.cornerStyle = .medium
        config.contentInsets = NSDirectionalEdgeInsets(top: 10, leading: 10, bottom: 10, trailing: 10)
        let button = UIButton(configuration: config)
        button.addAction(UIAction { _ in action() }, for: .touchUpInside)
        return button
    }

    private func makeTextButton(_ title: String, color: UIColor, action: @escaping () -> Void) -> UIButton {
        let button = UIButton(type: .system)
        button.setTitle(title, for: .normal)
        button.setTitleColor(color, for: .normal)
        button.titleLabel?.font = .systemFont(ofSize: 13, weight: .semibold)
        button.addAction(UIAction { _ in action() }, for: .touchUpInside)
        return button
    }

    private func plainButtonConfiguration(title: String) -> UIButton.Configuration {
        var config = UIButton.Configuration.plain()
        config.title = title
        config.baseForegroundColor = .systemBlue
        config.contentInsets = NSDirectionalEdgeInsets(top: 4, leading: 6, bottom: 4, trailing: 6)
        return config
    }

    // MARK: - Tarjeta de contacto

    private func makeContactCard() -> UIView {
        let card = GradientView()
        card.gradientLayer.colors = [
            UIColor(red: 0.18, green: 0.36, blue: 0.92, alpha: 1).cgColor,
            UIColor(red: 0.48, green: 0.27, blue: 0.94, alpha: 1).cgColor
        ]
        card.gradientLayer.startPoint = CGPoint(x: 0, y: 0)
        card.gradientLayer.endPoint = CGPoint(x: 1, y: 1)
        card.layer.cornerRadius = 22
        card.clipsToBounds = true
        let inner = UIStackView()
        inner.axis = .vertical
        inner.spacing = 10
        inner.translatesAutoresizingMaskIntoConstraints = false
        card.addSubview(inner)
        NSLayoutConstraint.activate([
            inner.topAnchor.constraint(equalTo: card.topAnchor, constant: 18),
            inner.leadingAnchor.constraint(equalTo: card.leadingAnchor, constant: 16),
            inner.trailingAnchor.constraint(equalTo: card.trailingAnchor, constant: -16),
            inner.bottomAnchor.constraint(equalTo: card.bottomAnchor, constant: -16)
        ])

        let iconWrap = UIView()
        iconWrap.backgroundColor = UIColor.white.withAlphaComponent(0.18)
        iconWrap.layer.cornerRadius = 22
        iconWrap.translatesAutoresizingMaskIntoConstraints = false
        iconWrap.widthAnchor.constraint(equalToConstant: 44).isActive = true
        iconWrap.heightAnchor.constraint(equalToConstant: 44).isActive = true
        let icon = UIImageView(image: UIImage(systemName: "envelope.fill"))
        icon.tintColor = .white
        icon.contentMode = .scaleAspectFit
        icon.translatesAutoresizingMaskIntoConstraints = false
        iconWrap.addSubview(icon)
        NSLayoutConstraint.activate([
            icon.centerXAnchor.constraint(equalTo: iconWrap.centerXAnchor),
            icon.centerYAnchor.constraint(equalTo: iconWrap.centerYAnchor),
            icon.widthAnchor.constraint(equalToConstant: 21),
            icon.heightAnchor.constraint(equalToConstant: 21)
        ])
        let titles = UIStackView()
        titles.axis = .vertical
        titles.spacing = 2
        let title = UILabel()
        title.text = "Escríbeme al privado"
        title.textColor = .white
        title.font = .systemFont(ofSize: 20, weight: .bold)
        let subtitle = UILabel()
        subtitle.text = "Comentarios, sugerencias, errores o felicitaciones"
        subtitle.textColor = UIColor.white.withAlphaComponent(0.86)
        subtitle.font = .systemFont(ofSize: 12, weight: .medium)
        subtitle.numberOfLines = 0
        titles.addArrangedSubview(title)
        titles.addArrangedSubview(subtitle)
        let header = UIStackView(arrangedSubviews: [iconWrap, titles])
        header.axis = .horizontal
        header.spacing = 10
        header.alignment = .center
        inner.addArrangedSubview(header)

        let body = UILabel()
        body.text = "¿Quieres contarme algo en privado? Escríbeme directamente a mi correo: solo yo lo leo."
        body.textColor = UIColor.white.withAlphaComponent(0.94)
        body.font = .systemFont(ofSize: 14)
        body.numberOfLines = 0
        inner.addArrangedSubview(body)

        let emailWrap = UIView()
        emailWrap.backgroundColor = UIColor.white.withAlphaComponent(0.16)
        emailWrap.layer.cornerRadius = 12
        let emailLabel = UILabel()
        emailLabel.text = CommentMail.contactEmail
        emailLabel.textColor = .white
        emailLabel.font = .systemFont(ofSize: 17, weight: .bold)
        emailLabel.textAlignment = .center
        emailLabel.adjustsFontSizeToFitWidth = true
        emailLabel.minimumScaleFactor = 0.8
        emailLabel.translatesAutoresizingMaskIntoConstraints = false
        emailWrap.addSubview(emailLabel)
        NSLayoutConstraint.activate([
            emailLabel.topAnchor.constraint(equalTo: emailWrap.topAnchor, constant: 9),
            emailLabel.bottomAnchor.constraint(equalTo: emailWrap.bottomAnchor, constant: -9),
            emailLabel.leadingAnchor.constraint(equalTo: emailWrap.leadingAnchor, constant: 10),
            emailLabel.trailingAnchor.constraint(equalTo: emailWrap.trailingAnchor, constant: -10)
        ])
        inner.addArrangedSubview(emailWrap)

        let writeButton = makeFilledButton("Escribir correo", background: .white,
                                           foreground: UIColor(red: 0.17, green: 0.31, blue: 0.85, alpha: 1)) { [weak self] in
            self?.composeEmail()
        }
        let copyButton = makeFilledButton("Copiar correo", background: UIColor.white.withAlphaComponent(0.18)) { [weak self] in
            self?.copyEmail()
        }
        let buttons = UIStackView(arrangedSubviews: [writeButton, copyButton])
        buttons.axis = .horizontal
        buttons.spacing = 8
        buttons.distribution = .fillEqually
        inner.addArrangedSubview(buttons)

        let note = UILabel()
        note.text = "Web oficial: \(CommentMail.officialSite) · YouTube: @NavegadorMovil"
        note.textColor = UIColor.white.withAlphaComponent(0.78)
        note.font = .systemFont(ofSize: 11)
        note.textAlignment = .center
        note.numberOfLines = 0
        inner.addArrangedSubview(note)
        return card
    }

    // MARK: - Formulario

    private func makeFormCard() -> UIView {
        let (card, inner) = makeCard()

        let kindRow = UIStackView()
        kindRow.axis = .horizontal
        kindRow.alignment = .center
        kindRow.spacing = 8
        let kindTitle = UILabel()
        kindTitle.text = "Tipo"
        kindTitle.font = .systemFont(ofSize: 15, weight: .semibold)
        kindRow.addArrangedSubview(kindTitle)
        kindRow.addArrangedSubview(UIView())
        kindButton.configuration = plainButtonConfiguration(title: "\(selectedKind) ▾")
        kindButton.showsMenuAsPrimaryAction = true
        kindButton.menu = makeKindMenu()
        kindButton.accessibilityLabel = "Tipo de comentario"
        kindRow.addArrangedSubview(kindButton)
        inner.addArrangedSubview(kindRow)

        let messageTitle = UILabel()
        messageTitle.text = "Tu comentario"
        messageTitle.font = .systemFont(ofSize: 15, weight: .semibold)
        inner.addArrangedSubview(messageTitle)

        messageView.translatesAutoresizingMaskIntoConstraints = false
        messageView.heightAnchor.constraint(equalToConstant: 128).isActive = true
        messageView.backgroundColor = .tertiarySystemFill
        messageView.layer.cornerRadius = 12
        messageView.clipsToBounds = true
        messageView.font = .preferredFont(forTextStyle: .body)
        messageView.textColor = .label
        messageView.textContainerInset = UIEdgeInsets(top: 12, left: 9, bottom: 10, right: 9)
        messageView.delegate = self
        messageView.accessibilityLabel = "Tu comentario"
        messageView.inputAccessoryView = makeKeyboardToolbar()
        inner.addArrangedSubview(messageView)

        messagePlaceholder.text = "Cuéntame qué piensas, qué mejorarías o qué error encontraste…"
        messagePlaceholder.font = .preferredFont(forTextStyle: .body)
        messagePlaceholder.textColor = .placeholderText
        messagePlaceholder.numberOfLines = 0
        messagePlaceholder.translatesAutoresizingMaskIntoConstraints = false
        messagePlaceholder.isUserInteractionEnabled = false
        messageView.addSubview(messagePlaceholder)
        NSLayoutConstraint.activate([
            messagePlaceholder.topAnchor.constraint(equalTo: messageView.topAnchor, constant: 12),
            messagePlaceholder.leadingAnchor.constraint(equalTo: messageView.leadingAnchor, constant: 14),
            messagePlaceholder.trailingAnchor.constraint(equalTo: messageView.trailingAnchor, constant: -14)
        ])

        counterLabel.font = .systemFont(ofSize: 11)
        counterLabel.textColor = .secondaryLabel
        counterLabel.textAlignment = .right
        counterLabel.text = "0 / \(CommentMail.maxLength)"
        inner.addArrangedSubview(counterLabel)

        contactField.borderStyle = .roundedRect
        contactField.backgroundColor = .tertiarySystemFill
        contactField.font = .preferredFont(forTextStyle: .body)
        contactField.placeholder = "Tu correo o usuario (opcional, para responderte)"
        contactField.autocapitalizationType = .none
        contactField.autocorrectionType = .no
        contactField.keyboardType = .emailAddress
        contactField.returnKeyType = .done
        contactField.clearButtonMode = .whileEditing
        contactField.delegate = self
        contactField.accessibilityLabel = "Tu correo o usuario (opcional)"
        contactField.inputAccessoryView = makeKeyboardToolbar()
        inner.addArrangedSubview(contactField)

        errorLabel.font = .systemFont(ofSize: 12)
        errorLabel.textColor = .systemRed
        errorLabel.numberOfLines = 0
        errorLabel.isHidden = true
        inner.addArrangedSubview(errorLabel)

        let hint = UILabel()
        hint.text = "Se guarda solo en este dispositivo. Al pulsar «Enviar por correo» se abrirá tu aplicación de correo con el mensaje ya escrito; la app no envía nada por su cuenta."
        hint.font = .systemFont(ofSize: 12)
        hint.textColor = .secondaryLabel
        hint.numberOfLines = 0
        inner.addArrangedSubview(hint)

        let saveButton = makeFilledButton("Guardar", background: .tertiarySystemFill, foreground: .label) { [weak self] in
            self?.saveDraft()
        }
        let sendButton = makeFilledButton("Enviar por correo",
                                          background: UIColor(red: 0.21, green: 0.40, blue: 0.94, alpha: 1)) { [weak self] in
            self?.sendNewComment()
        }
        let buttons = UIStackView(arrangedSubviews: [saveButton, UIView(), sendButton])
        buttons.axis = .horizontal
        buttons.spacing = 8
        buttons.alignment = .center
        inner.addArrangedSubview(buttons)
        return card
    }

    private func makeKeyboardToolbar() -> UIToolbar {
        let toolbar = UIToolbar(frame: CGRect(x: 0, y: 0, width: 320, height: 44))
        toolbar.items = [
            UIBarButtonItem(barButtonSystemItem: .flexibleSpace, target: nil, action: nil),
            UIBarButtonItem(title: "Listo", style: .done, target: self, action: #selector(dismissKeyboard))
        ]
        return toolbar
    }

    @objc private func dismissKeyboard() {
        view.endEditing(true)
    }

    private func makeKindMenu() -> UIMenu {
        let actions: [UIMenuElement] = CommentMail.kinds.map { kind in
            UIAction(title: kind, state: kind == selectedKind ? .on : .off) { [weak self] _ in
                guard let self = self else { return }
                self.selectedKind = kind
                self.kindButton.configuration = self.plainButtonConfiguration(title: "\(kind) ▾")
                self.kindButton.menu = self.makeKindMenu()
            }
        }
        return UIMenu(children: actions)
    }

    // MARK: - Comentarios guardados

    private func makeSavedHeader() -> UIView {
        let header = UIStackView()
        header.axis = .horizontal
        header.alignment = .center
        header.spacing = 6
        let title = UILabel()
        title.text = "Tus comentarios"
        title.font = .systemFont(ofSize: 12, weight: .bold)
        title.textColor = .secondaryLabel
        savedHeaderCount.font = .systemFont(ofSize: 12, weight: .bold)
        savedHeaderCount.textColor = .systemBlue
        clearButton.setTitle("Borrar todos", for: .normal)
        clearButton.setTitleColor(.systemRed, for: .normal)
        clearButton.titleLabel?.font = .systemFont(ofSize: 13, weight: .semibold)
        clearButton.addAction(UIAction { [weak self] _ in self?.confirmClearAll() }, for: .touchUpInside)
        header.addArrangedSubview(title)
        header.addArrangedSubview(savedHeaderCount)
        header.addArrangedSubview(UIView())
        header.addArrangedSubview(clearButton)
        return header
    }

    private func refreshComments() {
        for item in savedStack.arrangedSubviews {
            savedStack.removeArrangedSubview(item)
            item.removeFromSuperview()
        }
        let comments = store.comments
        savedHeaderCount.text = "\(comments.count)"
        clearButton.isHidden = comments.isEmpty
        if comments.isEmpty {
            let (card, inner) = makeCard()
            let title = UILabel()
            title.text = "Todavía no has guardado comentarios"
            title.font = .systemFont(ofSize: 15, weight: .semibold)
            title.numberOfLines = 0
            let hint = UILabel()
            hint.text = "Escribe uno arriba y pulsa «Enviar por correo» o «Guardar». Los comentarios se quedan solo en este dispositivo."
            hint.font = .systemFont(ofSize: 12)
            hint.textColor = .secondaryLabel
            hint.numberOfLines = 0
            inner.addArrangedSubview(title)
            inner.addArrangedSubview(hint)
            savedStack.addArrangedSubview(card)
            return
        }
        for comment in comments {
            savedStack.addArrangedSubview(makeCommentCard(comment))
        }
    }

    private func makeCommentCard(_ comment: CommentEntry) -> UIView {
        let (card, inner) = makeCard()
        let head = UIStackView()
        head.axis = .horizontal
        head.alignment = .center
        head.spacing = 8
        let kind = UILabel()
        kind.text = comment.kind
        kind.font = .systemFont(ofSize: 12, weight: .bold)
        kind.textColor = .systemBlue
        let status = UILabel()
        status.text = comment.sent ? "Enviado por correo" : "Guardado"
        status.font = .systemFont(ofSize: 12, weight: .semibold)
        status.textColor = comment.sent ? .systemGreen : .secondaryLabel
        let date = UILabel()
        date.text = Formatted.date(comment.date)
        date.font = .systemFont(ofSize: 11)
        date.textColor = .secondaryLabel
        date.textAlignment = .right
        head.addArrangedSubview(kind)
        head.addArrangedSubview(status)
        head.addArrangedSubview(UIView())
        head.addArrangedSubview(date)
        inner.addArrangedSubview(head)

        let message = UILabel()
        message.text = comment.message
        message.font = .systemFont(ofSize: 14)
        message.numberOfLines = 0
        inner.addArrangedSubview(message)

        if !comment.contact.isEmpty {
            let contact = UILabel()
            contact.text = "Respuesta a: \(comment.contact)"
            contact.font = .systemFont(ofSize: 12)
            contact.textColor = .secondaryLabel
            contact.numberOfLines = 0
            inner.addArrangedSubview(contact)
        }

        let actions = UIStackView()
        actions.axis = .horizontal
        actions.spacing = 4
        actions.alignment = .center
        actions.addArrangedSubview(UIView())
        actions.addArrangedSubview(makeTextButton("Enviar", color: .systemBlue) { [weak self] in self?.sendSaved(comment) })
        actions.addArrangedSubview(makeTextButton("Copiar", color: .secondaryLabel) { [weak self] in self?.copySaved(comment) })
        actions.addArrangedSubview(makeTextButton("Eliminar", color: .systemRed) { [weak self] in self?.confirmDelete(comment) })
        inner.addArrangedSubview(actions)
        return card
    }

    // MARK: - Formulario y correo

    private func readForm() -> (kind: String, message: String, contact: String)? {
        let message = messageView.text.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !message.isEmpty else {
            errorLabel.text = "Escribe tu comentario antes de continuar."
            errorLabel.isHidden = false
            messageView.becomeFirstResponder()
            return nil
        }
        guard message.count <= CommentMail.maxLength else {
            errorLabel.text = "El comentario es demasiado largo (máximo \(CommentMail.maxLength) caracteres)."
            errorLabel.isHidden = false
            return nil
        }
        let contact = contactField.text?.trimmingCharacters(in: .whitespacesAndNewlines) ?? ""
        return (selectedKind, message, contact)
    }

    private func resetForm() {
        selectedKind = CommentMail.kinds[0]
        kindButton.configuration = plainButtonConfiguration(title: "\(selectedKind) ▾")
        kindButton.menu = makeKindMenu()
        messageView.text = ""
        messagePlaceholder.isHidden = false
        contactField.text = ""
        errorLabel.isHidden = true
        counterLabel.text = "0 / \(CommentMail.maxLength)"
    }

    private func saveDraft() {
        view.endEditing(true)
        guard let data = readForm() else { return }
        store.addComment(kind: data.kind, message: data.message, contact: data.contact)
        resetForm()
        refreshComments()
        showToast("Comentario guardado en este dispositivo.")
    }

    private func sendNewComment() {
        view.endEditing(true)
        guard let data = readForm() else { return }
        guard let entry = store.addComment(kind: data.kind, message: data.message, contact: data.contact) else { return }
        resetForm()
        openMail(for: entry)
    }

    private func composeEmail() {
        guard let url = CommentMail.genericMailtoURL() else {
            copyEmail()
            return
        }
        UIApplication.shared.open(url, options: [:]) { [weak self] success in
            DispatchQueue.main.async {
                guard let self = self else { return }
                if success {
                    self.showToast("Se abrió tu aplicación de correo.")
                } else {
                    UIPasteboard.general.string = CommentMail.contactEmail
                    self.showToast("No se pudo abrir el correo. Dirección copiada: \(CommentMail.contactEmail)")
                }
            }
        }
    }

    private func copyEmail() {
        UIPasteboard.general.string = CommentMail.contactEmail
        showToast("Correo copiado: \(CommentMail.contactEmail)")
    }

    private func openMail(for comment: CommentEntry) {
        guard let url = CommentMail.mailtoURL(kind: comment.kind, message: comment.message,
                                              contact: comment.contact) else {
            copyMailText(for: comment)
            return
        }
        UIApplication.shared.open(url, options: [:]) { [weak self] success in
            DispatchQueue.main.async {
                guard let self = self else { return }
                if success {
                    self.store.markCommentSent(comment.id)
                    self.refreshComments()
                    self.showToast("Se abrió tu aplicación de correo con el comentario.")
                } else {
                    self.copyMailText(for: comment)
                }
            }
        }
    }

    private func copyMailText(for comment: CommentEntry) {
        UIPasteboard.general.string = CommentMail.emailText(kind: comment.kind, message: comment.message,
                                                           contact: comment.contact)
        showToast("No se pudo abrir el correo. El mensaje se copió; envíalo a \(CommentMail.contactEmail).")
    }

    private func sendSaved(_ comment: CommentEntry) {
        openMail(for: comment)
    }

    private func copySaved(_ comment: CommentEntry) {
        UIPasteboard.general.string = CommentMail.emailText(kind: comment.kind, message: comment.message,
                                                           contact: comment.contact)
        showToast("Comentario copiado. Pégalo en un correo a \(CommentMail.contactEmail).")
    }

    private func confirmDelete(_ comment: CommentEntry) {
        let preview = comment.message.replacingOccurrences(of: "\n", with: " ")
        let short = preview.count > 60 ? String(preview.prefix(59)) + "…" : preview
        confirm(title: "Eliminar comentario",
                message: "¿Eliminar este comentario guardado?\n\n«\(short)»\n\nEsta acción no se puede deshacer.",
                actionTitle: "Eliminar") { [weak self] in
            self?.store.deleteComment(comment.id)
            self?.refreshComments()
            self?.showToast("Comentario eliminado.")
        }
    }

    private func confirmClearAll() {
        guard !store.comments.isEmpty else { return }
        confirm(title: "Borrar comentarios",
                message: "Se borrarán todos los comentarios guardados en este dispositivo.\n\nEsta acción no se puede deshacer.",
                actionTitle: "Borrar todo") { [weak self] in
            self?.store.clearComments()
            self?.refreshComments()
            self?.showToast("Comentarios borrados.")
        }
    }

    private func confirm(title: String, message: String, actionTitle: String, onConfirm: @escaping () -> Void) {
        let alert = UIAlertController(title: title, message: message, preferredStyle: .alert)
        alert.addAction(UIAlertAction(title: "Cancelar", style: .cancel))
        alert.addAction(UIAlertAction(title: actionTitle, style: .destructive) { _ in onConfirm() })
        present(alert, animated: true)
    }

    // MARK: - UITextViewDelegate / UITextFieldDelegate

    func textViewDidChange(_ textView: UITextView) {
        messagePlaceholder.isHidden = !textView.text.isEmpty
        counterLabel.text = "\(textView.text.count) / \(CommentMail.maxLength)"
        errorLabel.isHidden = true
    }

    func textView(_ textView: UITextView, shouldChangeTextIn range: NSRange,
                  replacementText text: String) -> Bool {
        let current = textView.text ?? ""
        let updated = (current as NSString).replacingCharacters(in: range, with: text)
        return updated.count <= CommentMail.maxLength
    }

    func textFieldShouldReturn(_ textField: UITextField) -> Bool {
        textField.resignFirstResponder()
        return true
    }
}
