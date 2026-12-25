import Foundation

enum Security {
    static let trackerDomains: [String] = [
        "doubleclick.net", "googlesyndication.com", "googleadservices.com", "googletagmanager.com",
        "googletagservices.com", "google-analytics.com", "adservice.google.com", "ads.google.com",
        "2mdn.net", "facebook.net", "adsrvr.org", "adnxs.com", "rubiconproject.com", "pubmatic.com",
        "criteo.com", "criteo.net", "taboola.com", "outbrain.com", "smartadserver.com",
        "casalemedia.com", "openx.net", "adroll.com", "adsafeprotected.com", "moatads.com",
        "bat.bing.com", "scorecardresearch.com", "quantserve.com", "hotjar.com", "mixpanel.com",
        "segment.io", "segment.com", "fullstory.com", "mouseflow.com", "crazyegg.com", "clarity.ms",
        "amplitude.com", "branch.io", "adjust.com", "appsflyer.com", "ads-twitter.com",
        "analytics.twitter.com", "ads.linkedin.com", "snap.licdn.com", "analytics.tiktok.com"
    ]

    static func isIPLiteral(_ host: String) -> Bool {
        let cleaned = host.trimmingCharacters(in: CharacterSet(charactersIn: "[]"))
        if cleaned.contains(":") {
            return cleaned.allSatisfy { $0.isHexDigit || $0 == ":" || $0 == "." }
        }
        let parts = cleaned.split(separator: ".", omittingEmptySubsequences: false)
        guard parts.count == 4 else { return false }
        return parts.allSatisfy { part in
            !part.isEmpty && part.count <= 3 && part.allSatisfy({ $0.isNumber }) && (Int(part) ?? 999) <= 255
        }
    }

    static func isLocalHost(_ host: String) -> Bool {
        var h = host.trimmingCharacters(in: .whitespacesAndNewlines).lowercased()
        while h.hasSuffix(".") { h.removeLast() }
        if h.isEmpty { return false }
        if h == "localhost" || h.hasSuffix(".localhost") || h.hasSuffix(".local") || h.hasSuffix(".internal") {
            return true
        }
        return isIPLiteral(h)
    }

    static func hostMatches(_ host: String, domains: [String]) -> Bool {
        var h = host.lowercased()
        while h.hasSuffix(".") { h.removeLast() }
        guard !h.isEmpty else { return false }
        return domains.contains { domain in
            var d = domain.lowercased().trimmingCharacters(in: .whitespacesAndNewlines)
            while d.hasSuffix(".") { d.removeLast() }
            return !d.isEmpty && (h == d || h.hasSuffix("." + d))
        }
    }

    static func normalizeDomain(_ text: String) -> String? {
        var value = text.trimmingCharacters(in: .whitespacesAndNewlines).lowercased()
        guard !value.isEmpty, !value.contains(where: { $0.isWhitespace }) else { return nil }
        if !value.contains("://") { value = "https://" + value }
        guard let host = URLComponents(string: value)?.host?.lowercased(), !host.isEmpty else { return nil }
        var h = host
        while h.hasPrefix(".") { h.removeFirst() }
        while h.hasSuffix(".") { h.removeLast() }
        if h.hasPrefix("www.") { h.removeFirst(4) }
        // Misma validación que normalize_block_domain en la versión de PC.
        let pattern = "^(?=.{4,253}$)([a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\\.)+"
            + "(?:[a-z]{2,63}|xn--[a-z0-9-]{2,59})$"
        guard h.range(of: pattern, options: .regularExpression) != nil else { return nil }
        return h
    }

    static func upgradedURL(_ url: URL, enabled: Bool) -> URL? {
        guard enabled, url.scheme?.lowercased() == "http", let host = url.host, !isLocalHost(host) else { return nil }
        var text = url.absoluteString
        guard text.lowercased().hasPrefix("http://") else { return nil }
        text = "https://" + String(text.dropFirst(7))
        return URL(string: text)
    }

    static func ruleListJSON(_ settings: BrowserSettings) -> String? {
        var domains: [String] = []
        if settings.blockTrackers { domains.append(contentsOf: trackerDomains) }
        for raw in settings.blocklist {
            guard let domain = normalizeDomain(raw), !domains.contains(domain) else { continue }
            domains.append(domain)
        }
        guard !domains.isEmpty else { return nil }
        var rules: [[String: Any]] = []
        for domain in domains {
            // El filtro se aplica a la URL del recurso (no a la página que lo incrusta):
            // bloquea el dominio y cualquiera de sus subdominios, con http o https.
            // WebKit no admite alternancia «|» en url-filter; el ancla «^» y el grupo
            // opcional de subdominio son suficientes para no confundir dominios parecidos.
            let literal = domain.replacingOccurrences(of: ".", with: "\\.")
            let filter = "^https?://([^/]*@)?([^/]+\\.)?" + literal + "[:/]"
            rules.append([
                "trigger": ["url-filter": filter],
                "action": ["type": "block"]
            ])
        }
        guard let data = try? JSONSerialization.data(withJSONObject: rules, options: [.sortedKeys]),
              let text = String(data: data, encoding: .utf8) else { return nil }
        return text
    }
}
