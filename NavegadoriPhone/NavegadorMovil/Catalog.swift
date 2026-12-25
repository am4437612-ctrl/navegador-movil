import Foundation

enum SearchEngine: String, CaseIterable {
    case google, duckduckgo, bing, brave, startpage, ecosia

    var name: String {
        switch self {
        case .google: return "Google"
        case .duckduckgo: return "DuckDuckGo"
        case .bing: return "Bing"
        case .brave: return "Brave"
        case .startpage: return "Startpage"
        case .ecosia: return "Ecosia"
        }
    }

    var template: String {
        switch self {
        case .google: return "https://www.google.com/search?q={q}"
        case .duckduckgo: return "https://duckduckgo.com/?q={q}"
        case .bing: return "https://www.bing.com/search?q={q}"
        case .brave: return "https://search.brave.com/search?q={q}"
        case .startpage: return "https://www.startpage.com/sp/search?query={q}"
        case .ecosia: return "https://www.ecosia.org/search?q={q}"
        }
    }

    func searchURL(_ query: String) -> String {
        let allowed = CharacterSet(charactersIn: "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-._~")
        let encoded = query.addingPercentEncoding(withAllowedCharacters: allowed) ?? query
        return template.replacingOccurrences(of: "{q}", with: encoded)
    }
}

struct AppEntry: Codable, Equatable {
    var name: String
    var url: String
    var category: String
    var color: String
    var glyph: String
    var pinned: Bool
    var isCustom: Bool

    init(name: String, url: String, category: String, color: String, glyph: String,
         pinned: Bool, isCustom: Bool = false) {
        self.name = name
        self.url = url
        self.category = category
        self.color = color
        self.glyph = glyph
        self.pinned = pinned
        self.isCustom = isCustom
    }
}

struct HistoryEntry: Codable {
    var title: String
    var url: String
    var date: Date
}

struct BrowserSettings: Codable {
    var searchEngine: String = "google"
    var homepage: String = "start"
    var theme: String = "system"
    var desktopSites: Bool = false
    var blockTrackers: Bool = true
    var httpsOnly: Bool = true
    var sendDnt: Bool = true
    var clearOnExit: Bool = false
    var blocklist: [String] = []

    var engine: SearchEngine { SearchEngine(rawValue: searchEngine) ?? .google }

    init() {}

    private enum CodingKeys: String, CodingKey {
        case searchEngine, homepage, theme, desktopSites, blockTrackers
        case httpsOnly, sendDnt, clearOnExit, blocklist
    }

    // Decodifica con valores por defecto para no perder datos al añadir ajustes nuevos.
    init(from decoder: Decoder) throws {
        let container = try decoder.container(keyedBy: CodingKeys.self)
        searchEngine = try container.decodeIfPresent(String.self, forKey: .searchEngine) ?? "google"
        homepage = try container.decodeIfPresent(String.self, forKey: .homepage) ?? "start"
        theme = try container.decodeIfPresent(String.self, forKey: .theme) ?? "system"
        desktopSites = try container.decodeIfPresent(Bool.self, forKey: .desktopSites) ?? false
        blockTrackers = try container.decodeIfPresent(Bool.self, forKey: .blockTrackers) ?? true
        httpsOnly = try container.decodeIfPresent(Bool.self, forKey: .httpsOnly) ?? true
        sendDnt = try container.decodeIfPresent(Bool.self, forKey: .sendDnt) ?? true
        clearOnExit = try container.decodeIfPresent(Bool.self, forKey: .clearOnExit) ?? false
        blocklist = try container.decodeIfPresent([String].self, forKey: .blocklist) ?? []
    }

    // Codificación explícita para conservar claves aunque se añadan ajustes nuevos.
    func encode(to encoder: Encoder) throws {
        var container = encoder.container(keyedBy: CodingKeys.self)
        try container.encode(searchEngine, forKey: .searchEngine)
        try container.encode(homepage, forKey: .homepage)
        try container.encode(theme, forKey: .theme)
        try container.encode(desktopSites, forKey: .desktopSites)
        try container.encode(blockTrackers, forKey: .blockTrackers)
        try container.encode(httpsOnly, forKey: .httpsOnly)
        try container.encode(sendDnt, forKey: .sendDnt)
        try container.encode(clearOnExit, forKey: .clearOnExit)
        try container.encode(blocklist, forKey: .blocklist)
    }
}

struct BrowserState: Codable {
    var settings: BrowserSettings = BrowserSettings()
    var apps: [AppEntry] = Catalog.defaultApps
    var history: [HistoryEntry] = []
    var bookmarks: [HistoryEntry] = []
}

enum Catalog {
    static let categories = ["Buscadores", "Redes sociales", "Mensajería", "Vídeo y música",
                             "Compras", "Productividad", "Información", "Viajes", "Ocio"]
    static let customCategory = "Personalizada"
    static let pinnedLimit = 8
    static let palette = ["#4F7CFF", "#FF6B6B", "#12B886", "#845EF7", "#339AF0",
                          "#F06595", "#F59F00", "#20A4F3", "#0CA678", "#E64980"]

    /// Color estable derivado de la URL, como en la versión de PC.
    static func gradientColor(for url: String) -> String {
        var seed = 0
        for (index, scalar) in url.unicodeScalars.enumerated() {
            seed += (index + 1) * Int(scalar.value)
        }
        return palette[abs(seed) % palette.count]
    }

    static let defaultApps: [AppEntry] = [
        AppEntry(name: "Google", url: "https://www.google.com", category: "Buscadores", color: "#4285F4", glyph: "G", pinned: true),
        AppEntry(name: "DuckDuckGo", url: "https://duckduckgo.com", category: "Buscadores", color: "#DE5833", glyph: "Dg", pinned: false),
        AppEntry(name: "Bing", url: "https://www.bing.com", category: "Buscadores", color: "#008373", glyph: "B", pinned: false),
        AppEntry(name: "Instagram", url: "https://www.instagram.com", category: "Redes sociales", color: "#D62976", glyph: "IG", pinned: true),
        AppEntry(name: "X", url: "https://x.com", category: "Redes sociales", color: "#14171A", glyph: "X", pinned: true),
        AppEntry(name: "Facebook", url: "https://www.facebook.com", category: "Redes sociales", color: "#1877F2", glyph: "fb", pinned: false),
        AppEntry(name: "TikTok", url: "https://www.tiktok.com", category: "Redes sociales", color: "#111111", glyph: "tt", pinned: false),
        AppEntry(name: "Reddit", url: "https://www.reddit.com", category: "Redes sociales", color: "#FF4500", glyph: "R", pinned: false),
        AppEntry(name: "Pinterest", url: "https://www.pinterest.com", category: "Redes sociales", color: "#E60023", glyph: "P", pinned: false),
        AppEntry(name: "LinkedIn", url: "https://www.linkedin.com", category: "Redes sociales", color: "#0A66C2", glyph: "in", pinned: false),
        AppEntry(name: "WhatsApp", url: "https://web.whatsapp.com", category: "Mensajería", color: "#25D366", glyph: "wa", pinned: true),
        AppEntry(name: "Telegram", url: "https://web.telegram.org/a/", category: "Mensajería", color: "#229ED9", glyph: "tg", pinned: false),
        AppEntry(name: "Discord", url: "https://discord.com/app", category: "Mensajería", color: "#5865F2", glyph: "dc", pinned: false),
        AppEntry(name: "YouTube", url: "https://www.youtube.com", category: "Vídeo y música", color: "#FF0033", glyph: "▶", pinned: true),
        AppEntry(name: "Netflix", url: "https://www.netflix.com", category: "Vídeo y música", color: "#E50914", glyph: "N", pinned: false),
        AppEntry(name: "Twitch", url: "https://www.twitch.tv", category: "Vídeo y música", color: "#9146FF", glyph: "Tw", pinned: false),
        AppEntry(name: "Spotify", url: "https://open.spotify.com", category: "Vídeo y música", color: "#1DB954", glyph: "Sp", pinned: false),
        AppEntry(name: "YouTube Music", url: "https://music.youtube.com", category: "Vídeo y música", color: "#FF0000", glyph: "YT", pinned: false),
        AppEntry(name: "Mercado Libre", url: "https://www.mercadolibre.com", category: "Compras", color: "#FFE600", glyph: "ML", pinned: true),
        AppEntry(name: "Amazon", url: "https://www.amazon.es", category: "Compras", color: "#FF9900", glyph: "az", pinned: false),
        AppEntry(name: "eBay", url: "https://www.ebay.es", category: "Compras", color: "#E53238", glyph: "eB", pinned: false),
        AppEntry(name: "AliExpress", url: "https://es.aliexpress.com", category: "Compras", color: "#FF4747", glyph: "AE", pinned: false),
        AppEntry(name: "Gmail", url: "https://mail.google.com", category: "Productividad", color: "#EA4335", glyph: "M", pinned: true),
        AppEntry(name: "Google Drive", url: "https://drive.google.com", category: "Productividad", color: "#0F9D58", glyph: "Dr", pinned: false),
        AppEntry(name: "Google Calendar", url: "https://calendar.google.com", category: "Productividad", color: "#4285F4", glyph: "31", pinned: false),
        AppEntry(name: "Outlook", url: "https://outlook.live.com/mail/", category: "Productividad", color: "#0078D4", glyph: "O", pinned: false),
        AppEntry(name: "Notion", url: "https://www.notion.so", category: "Productividad", color: "#111111", glyph: "N", pinned: false),
        AppEntry(name: "GitHub", url: "https://github.com", category: "Productividad", color: "#24292F", glyph: "GH", pinned: false),
        AppEntry(name: "Wikipedia", url: "https://es.wikipedia.org", category: "Información", color: "#3B3D42", glyph: "W", pinned: true),
        AppEntry(name: "Google Maps", url: "https://www.google.com/maps", category: "Información", color: "#34A853", glyph: "Mp", pinned: false),
        AppEntry(name: "Google Traductor", url: "https://translate.google.com", category: "Información", color: "#1A73E8", glyph: "Tr", pinned: false),
        AppEntry(name: "Google Noticias", url: "https://news.google.com", category: "Información", color: "#4285F4", glyph: "Gn", pinned: false),
        AppEntry(name: "Booking.com", url: "https://www.booking.com", category: "Viajes", color: "#003580", glyph: "Bk", pinned: false),
        AppEntry(name: "Airbnb", url: "https://www.airbnb.es", category: "Viajes", color: "#FF5A5F", glyph: "Ab", pinned: false),
        AppEntry(name: "Tripadvisor", url: "https://www.tripadvisor.es", category: "Viajes", color: "#00AA6C", glyph: "TA", pinned: false),
        AppEntry(name: "IMDb", url: "https://www.imdb.com", category: "Ocio", color: "#F5C518", glyph: "Im", pinned: false),
        AppEntry(name: "Crunchyroll", url: "https://www.crunchyroll.com", category: "Ocio", color: "#F47521", glyph: "Cr", pinned: false)
    ]
}
