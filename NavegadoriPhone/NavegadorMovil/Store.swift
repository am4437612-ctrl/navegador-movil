import Foundation

/// Comentario o sugerencia guardado solo en el dispositivo hasta que se envía por correo.
struct CommentEntry: Codable, Equatable {
    var id: UUID
    var kind: String
    var message: String
    var contact: String
    var date: Date
    var sent: Bool
}

final class BrowserStore {
    private(set) var settings: BrowserSettings
    private(set) var apps: [AppEntry]
    private(set) var history: [HistoryEntry]
    private(set) var bookmarks: [HistoryEntry]
    private(set) var comments: [CommentEntry]
    private let folder: URL
    private let fileURL: URL
    private let commentsURL: URL
    private let defaults: UserDefaults
    private static let maxHistory = 300
    private static let clearPendingKey = "NavegadorMovilBorrarAlInicio"

    init(defaults: UserDefaults = .standard) {
        let base = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask).first
            ?? URL(fileURLWithPath: NSTemporaryDirectory())
        let folderURL = base.appendingPathComponent("NavegadorMovil", isDirectory: true)
        let stateURL = folderURL.appendingPathComponent("estado.json")
        let commentsFileURL = folderURL.appendingPathComponent("comentarios.json")
        try? FileManager.default.createDirectory(at: folderURL, withIntermediateDirectories: true)

        var loaded = BrowserState()
        if let data = try? Data(contentsOf: stateURL),
           let decoded = try? JSONDecoder().decode(BrowserState.self, from: data) {
            loaded = decoded
        }
        var loadedComments: [CommentEntry] = []
        if let data = try? Data(contentsOf: commentsFileURL),
           let decoded = try? JSONDecoder().decode([CommentEntry].self, from: data) {
            loadedComments = decoded
        }
        // Conserva el orden del catálogo y las decisiones del usuario (fijadas, apps propias).
        let saved = Dictionary(loaded.apps.map { ($0.url, $0) }, uniquingKeysWith: { first, _ in first })
        var merged: [AppEntry] = Catalog.defaultApps.map { catalogApp in
            guard let previous = saved[catalogApp.url] else { return catalogApp }
            var app = catalogApp
            app.pinned = previous.pinned
            return app
        }
        for app in loaded.apps where app.isCustom && !Catalog.defaultApps.contains(where: { $0.url == app.url }) {
            if !merged.contains(where: { $0.url == app.url }) { merged.append(app) }
        }

        // Asigna todas las propiedades almacenadas antes de usar self (init seguro en Swift).
        self.folder = folderURL
        self.fileURL = stateURL
        self.commentsURL = commentsFileURL
        self.defaults = defaults
        self.settings = loaded.settings
        self.apps = merged
        self.history = loaded.history
        self.bookmarks = loaded.bookmarks
        self.comments = loadedComments
        save()
    }

    private func save() {
        let state = BrowserState(settings: settings, apps: apps, history: history, bookmarks: bookmarks)
        if let data = try? JSONEncoder().encode(state) {
            try? data.write(to: fileURL, options: .atomic)
        }
    }

    var searchEngine: SearchEngine { settings.engine }
    var pinnedApps: [AppEntry] { apps.filter { $0.pinned } }

    func updateSettings(_ change: (inout BrowserSettings) -> Void) {
        change(&settings)
        save()
    }

    func togglePinned(url: String) {
        guard let index = apps.firstIndex(where: { $0.url == url }) else { return }
        apps[index].pinned.toggle()
        save()
    }

    @discardableResult
    func addCustomApp(name: String, normalizedURL: String) -> AppEntry? {
        if apps.contains(where: { $0.url == normalizedURL }) { return nil }
        let cleanName = name.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !cleanName.isEmpty else { return nil }
        let glyph = UrlUtils.initialFor(cleanName)
        let color = Catalog.gradientColor(for: normalizedURL)
        let app = AppEntry(name: cleanName, url: normalizedURL, category: Catalog.customCategory,
                           color: color, glyph: glyph, pinned: true, isCustom: true)
        apps.append(app)
        save()
        return app
    }

    func deleteCustomApp(url: String) {
        apps.removeAll { $0.url == url && $0.isCustom }
        save()
    }

    func addHistory(title: String, url: String, isPrivate: Bool) {
        guard !isPrivate, let parsed = URL(string: url), let scheme = parsed.scheme?.lowercased(),
              scheme == "http" || scheme == "https", let host = parsed.host, !host.isEmpty,
              host != "inicio.navegador.local", host != "error.navegador.local" else { return }
        let cleanTitle = title.trimmingCharacters(in: .whitespacesAndNewlines)
        if let first = history.first, first.url == url {
            history[0].title = cleanTitle
            history[0].date = Date()
        } else {
            history.removeAll { $0.url == url }
            history.insert(HistoryEntry(title: cleanTitle, url: url, date: Date()), at: 0)
        }
        if history.count > Self.maxHistory { history.removeLast(history.count - Self.maxHistory) }
        save()
    }

    func clearHistory() {
        history.removeAll()
        save()
    }

    func isBookmarked(url: String) -> Bool {
        bookmarks.contains { $0.url == url }
    }

    @discardableResult
    func toggleBookmark(title: String, url: String) -> Bool {
        if let index = bookmarks.firstIndex(where: { $0.url == url }) {
            bookmarks.remove(at: index)
            save()
            return false
        }
        let cleanTitle = title.trimmingCharacters(in: .whitespacesAndNewlines)
        bookmarks.insert(HistoryEntry(title: cleanTitle.isEmpty ? UrlUtils.prettyURL(url) : cleanTitle, url: url, date: Date()), at: 0)
        save()
        return true
    }

    func removeBookmark(url: String) {
        bookmarks.removeAll { $0.url == url }
        save()
    }

    func clearBookmarks() {
        bookmarks.removeAll()
        save()
    }

    func topSites(limit: Int) -> [HistoryEntry] {
        var counts: [String: (entry: HistoryEntry, count: Int)] = [:]
        for item in history {
            if var current = counts[item.url] {
                current.count += 1
                if item.date > current.entry.date { current.entry = item }
                counts[item.url] = current
            } else {
                counts[item.url] = (item, 1)
            }
        }
        let sorted = counts.values.sorted {
            if $0.count != $1.count { return $0.count > $1.count }
            return $0.entry.date > $1.entry.date
        }
        return sorted.prefix(limit).map { $0.entry }
    }

    func recent(limit: Int) -> [HistoryEntry] {
        Array(history.prefix(limit))
    }

    // MARK: - Comentarios y sugerencias (locales hasta que el usuario los envía por correo)

    private func saveComments() {
        if let data = try? JSONEncoder().encode(comments) {
            try? data.write(to: commentsURL, options: .atomic)
        }
    }

    @discardableResult
    func addComment(kind: String, message: String, contact: String) -> CommentEntry? {
        let cleanMessage = message.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !cleanMessage.isEmpty, cleanMessage.count <= 2000 else { return nil }
        let cleanContact = contact.trimmingCharacters(in: .whitespacesAndNewlines)
        let cleanKind = kind.isEmpty ? "Sugerencia" : kind
        let entry = CommentEntry(id: UUID(), kind: cleanKind, message: cleanMessage, contact: cleanContact,
                                 date: Date(), sent: false)
        comments.insert(entry, at: 0)
        saveComments()
        return entry
    }

    func markCommentSent(_ id: UUID) {
        guard let index = comments.firstIndex(where: { $0.id == id }) else { return }
        comments[index].sent = true
        saveComments()
    }

    func deleteComment(_ id: UUID) {
        comments.removeAll { $0.id == id }
        saveComments()
    }

    func clearComments() {
        comments.removeAll()
        saveComments()
    }

    // MARK: - Borrado al salir (equivalente a la marca de la versión de PC)

    func markClearPending() {
        defaults.set(true, forKey: Self.clearPendingKey)
    }

    func consumeClearPending() -> Bool {
        let pending = defaults.bool(forKey: Self.clearPendingKey)
        if pending { defaults.removeObject(forKey: Self.clearPendingKey) }
        return pending
    }
}
