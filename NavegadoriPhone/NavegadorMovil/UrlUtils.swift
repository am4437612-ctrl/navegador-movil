import Foundation

enum UrlUtils {
    static let desktopUA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    static let externalSchemes: Set<String> = [
        "mailto", "tel", "sms", "whatsapp", "tg", "intent", "market", "geo",
        "magnet", "bitcoin", "ethereum", "spotify", "zoommtg", "skype", "steam"
    ]

    private static func hasScheme(_ lower: String) -> Bool {
        lower.range(of: "^[a-z][a-z0-9+.-]*://", options: .regularExpression) != nil
    }

    private static func allDigits(_ text: String) -> Bool {
        !text.isEmpty && text.allSatisfy { $0.isNumber }
    }

    private static func isIPv4(_ host: String) -> Bool {
        let parts = host.split(separator: ".", omittingEmptySubsequences: false)
        guard parts.count == 4 else { return false }
        return parts.allSatisfy { part in
            guard !part.isEmpty, part.count <= 3, part.allSatisfy({ $0.isNumber }), let value = Int(part) else { return false }
            return value <= 255
        }
    }

    private static func isIPv6Bracket(_ host: String) -> Bool {
        guard host.hasPrefix("["), host.hasSuffix("]") else { return false }
        let inner = host.dropFirst().dropLast()
        guard inner.contains(":") else { return false }
        let allowed = CharacterSet(charactersIn: "0123456789abcdefABCDEF:.")
        return inner.unicodeScalars.allSatisfy { allowed.contains($0) }
    }

    /// Devuelve solo el host (sin puerto, usuario ni ruta) en minúsculas.
    private static func hostPart(_ text: String) -> String {
        let cut = text.firstIndex(where: { $0 == "/" || $0 == "?" || $0 == "#" }) ?? text.endIndex
        var hostPort = String(text[..<cut])
        if let at = hostPort.lastIndex(of: "@") {
            hostPort = String(hostPort[hostPort.index(after: at)...])
        }
        if hostPort.hasPrefix("[") {
            guard let close = hostPort.firstIndex(of: "]") else { return "" }
            return String(hostPort[...close]).lowercased()
        }
        if let colon = hostPort.lastIndex(of: ":"), hostPort.firstIndex(of: ":") == colon {
            let port = String(hostPort[hostPort.index(after: colon)...])
            if allDigits(port) { hostPort = String(hostPort[..<colon]) }
        }
        var host = hostPort.lowercased()
        while host.hasSuffix(".") { host.removeLast() }
        return host
    }

    static func looksLikeURL(_ raw: String) -> Bool {
        let text = raw.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !text.isEmpty, !text.contains(where: { $0.isWhitespace }) else { return false }
        let lower = text.lowercased()
        if hasScheme(lower) || lower.hasPrefix("about:") || lower.hasPrefix("data:") { return true }
        let h = hostPart(text)
        guard !h.isEmpty else { return false }
        if h == "localhost" || isIPv4(h) || isIPv6Bracket(h) { return true }
        let labels = h.split(separator: ".", omittingEmptySubsequences: false)
        guard labels.count >= 2 else { return false }
        for label in labels {
            guard let first = label.first, let last = label.last,
                  first.isLetter || first.isNumber, last.isLetter || last.isNumber,
                  label.allSatisfy({ $0.isLetter || $0.isNumber || $0 == "-" }) else { return false }
        }
        let tld = String(labels[labels.count - 1])
        if tld.hasPrefix("xn--") {
            return tld.count > 4
        }
        return tld.count >= 2 && tld.allSatisfy({ $0.isLetter })
    }

    static func toURLString(_ raw: String) -> String {
        let text = raw.trimmingCharacters(in: .whitespacesAndNewlines)
        let lower = text.lowercased()
        if hasScheme(lower) || lower.hasPrefix("about:") || lower.hasPrefix("data:") { return text }
        let h = hostPart(text)
        if h == "localhost" || h.hasSuffix(".localhost") || h.hasSuffix(".local") || h.hasSuffix(".internal")
            || isIPv4(h) || isIPv6Bracket(h) {
            return "http://" + text
        }
        return "https://" + text
    }

    static func resolveInput(_ raw: String, engine: SearchEngine) -> String? {
        let text = raw.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !text.isEmpty else { return nil }
        if looksLikeURL(text) { return toURLString(text) }
        return engine.searchURL(text)
    }

    /// Como `resolveInput` pero solo acepta direcciones http(s), sin búsquedas.
    static func normalizeURLOnly(_ raw: String) -> String? {
        let text = raw.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !text.isEmpty, !text.contains(where: { $0.isWhitespace }) else { return nil }
        let lower = text.lowercased()
        if hasScheme(lower) {
            guard lower.hasPrefix("http://") || lower.hasPrefix("https://") else { return nil }
            guard let comps = URLComponents(string: text), let host = comps.host, !host.isEmpty else { return nil }
            return text
        }
        if lower.hasPrefix("//") {
            guard let comps = URLComponents(string: "https:" + text), let host = comps.host, !host.isEmpty else { return nil }
            return "https:" + text
        }
        let cut = text.firstIndex(where: { $0 == "/" || $0 == "?" || $0 == "#" }) ?? text.endIndex
        if text[..<cut].contains("@") { return nil }
        guard looksLikeURL(text) else { return nil }
        let result = toURLString(text)
        guard let comps = URLComponents(string: result), let host = comps.host, !host.isEmpty else { return nil }
        return result
    }

    /// Interpreta la página de inicio: `"start"` para la integrada o una URL válida.
    static func normalizeHomepage(_ raw: String) -> String? {
        let text = raw.trimmingCharacters(in: .whitespacesAndNewlines)
        let low = text.lowercased()
        if text.isEmpty || ["inicio", "start", "home", "página de inicio", "pagina de inicio"].contains(low) {
            return "start"
        }
        return normalizeURLOnly(text)
    }

    static func host(of url: String) -> String {
        URL(string: url)?.host?.lowercased() ?? ""
    }

    static func initialFor(_ text: String) -> String {
        for ch in text {
            if ch.isLetter || ch.isNumber { return String(ch).uppercased() }
        }
        return "•"
    }

    static func prettyURL(_ url: String) -> String {
        var text = url
        if text.hasPrefix("https://") { text.removeFirst(8) }
        else if text.hasPrefix("http://") { text.removeFirst(7) }
        if text.hasPrefix("www.") { text.removeFirst(4) }
        if text.count > 1, text.hasSuffix("/") { text.removeLast() }
        return text
    }
}
