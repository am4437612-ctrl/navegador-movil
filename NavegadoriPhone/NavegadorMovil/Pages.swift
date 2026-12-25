import Foundation

enum Pages {
    static let startHost = "inicio.navegador.local"
    static let errorHost = "error.navegador.local"

    static func escape(_ text: String) -> String {
        var out = ""
        out.reserveCapacity(text.count + 16)
        for ch in text {
            switch ch {
            case "&": out += "&amp;"
            case "<": out += "&lt;"
            case ">": out += "&gt;"
            case "\"": out += "&quot;"
            case "'": out += "&#39;"
            default: out.append(ch)
            }
        }
        return out
    }

    private static func css() -> String {
        """
        *{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
        :root{--bg:#F3F5FA;--card:#FFFFFF;--text:#111827;--muted:#8A93A6;--sub:#4B5563;--line:#EEF1F6;--field:#FFFFFF}
        @media (prefers-color-scheme: dark){:root{--bg:#0E1118;--card:#181D28;--text:#F3F5FA;--muted:#8F98AB;--sub:#C3C9D6;--line:#262D3B;--field:#FFFFFF}}
        body{margin:0;font-family:-apple-system,BlinkMacSystemFont,'SF Pro Text','Segoe UI',sans-serif;background:var(--bg);color:var(--text);-webkit-text-size-adjust:100%}
        .hero{background:linear-gradient(135deg,#3566F0,#6B46E5);padding:26px 16px 22px;color:#fff}
        .brand{display:flex;align-items:center;gap:10px;font-weight:700;font-size:20px;margin-bottom:4px}
        .logo{width:36px;height:36px;border-radius:12px;background:rgba(255,255,255,.22);display:flex;align-items:center;justify-content:center;font-size:18px}
        .sub{opacity:.9;font-size:13px;margin:0 0 14px 2px}
        .search{display:flex;background:#fff;border-radius:26px;padding:4px 4px 4px 16px;align-items:center;box-shadow:0 8px 24px rgba(0,0,0,.18)}
        .search input{flex:1;min-width:0;border:0;outline:0;font-size:16px;padding:10px 0;background:transparent;color:#111827;-webkit-appearance:none}
        .search button{border:0;background:#3566F0;color:#fff;width:40px;height:40px;border-radius:50%;font-size:17px;flex:none}
        .wrap{padding:14px 14px 34px}
        .head{display:flex;align-items:center;justify-content:space-between;margin:18px 4px 10px}
        h2{font-size:12px;letter-spacing:.07em;text-transform:uppercase;color:var(--muted);margin:0;font-weight:700}
        .link{font-size:13px;color:#3566F0;text-decoration:none;font-weight:600}
        .grid{display:grid;grid-template-columns:repeat(4,1fr);gap:10px}
        .tile{background:var(--card);border-radius:16px;padding:12px 4px 10px;text-align:center;text-decoration:none;color:var(--text);display:block;box-shadow:0 1px 2px rgba(17,24,39,.08)}
        .ic{width:42px;height:42px;border-radius:13px;margin:0 auto 7px;display:flex;align-items:center;justify-content:center;font-weight:700;font-size:14px;color:#fff}
        .tile span{font-size:11.5px;color:var(--sub);display:block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
        .card{background:var(--card);border-radius:16px;overflow:hidden;box-shadow:0 1px 2px rgba(17,24,39,.08)}
        .row{display:flex;align-items:center;gap:11px;padding:10px 13px;text-decoration:none;color:var(--text);border-bottom:1px solid var(--line)}
        .row:last-child{border-bottom:0}
        .av{width:32px;height:32px;border-radius:10px;flex:none;display:flex;align-items:center;justify-content:center;color:#fff;font-weight:700;font-size:14px}
        .rt{flex:1;min-width:0}
        .rt b{display:block;font-size:14px;font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
        .rt small{display:block;font-size:11.5px;color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
        .note{text-align:center;color:var(--muted);font-size:12px;margin:22px 0 0;line-height:1.5}
        .banner{background:rgba(255,255,255,.18);border-radius:12px;padding:9px 12px;font-size:12px;margin-top:12px;line-height:1.4}
        .footlink{display:inline-block;margin-top:6px;font-size:13px;font-weight:600;color:#3566F0;text-decoration:none}
        @media (prefers-color-scheme: dark){.footlink{color:#8FA9FF}}
        """
    }

    static func startPage(engine: SearchEngine, apps: [AppEntry], top: [HistoryEntry], recent: [HistoryEntry], isPrivate: Bool) -> String {
        let pinned = apps.filter { $0.pinned }
        var html = "<!doctype html><html lang=\"es\"><head><meta charset=\"utf-8\">"
        html += "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1, viewport-fit=cover\">"
        html += "<title>Nueva pestaña</title><style>\(css())</style></head><body>"
        html += "<div class=\"hero\"><div class=\"brand\"><div class=\"logo\">🌐</div>Navegador Móvil</div>"
        html += "<p class=\"sub\">Busca en la web o escribe una dirección</p>"
        html += "<form class=\"search\" onsubmit=\"return buscar()\"><input id=\"q\" type=\"search\" placeholder=\"Buscar en \(escape(engine.name))\" autocomplete=\"off\" enterkeyhint=\"search\"><button type=\"submit\" aria-label=\"Buscar\">➤</button></form>"
        if isPrivate { html += "<div class=\"banner\">Navegación privada: no se guarda el historial y las cookies se borran al cerrar la pestaña.</div>" }
        html += "</div><div class=\"wrap\">"
        html += "<div class=\"head\"><h2>Mis apps</h2><a class=\"link\" href=\"/apps\">Más apps</a></div><div class=\"grid\">"
        if pinned.isEmpty {
            html += "<a class=\"tile\" href=\"/apps\"><div class=\"ic\" style=\"background:#3566F0\">＋</div><span>Añadir apps</span></a>"
        } else {
            for app in pinned {
                html += "<a class=\"tile\" href=\"\(escape(app.url))\"><div class=\"ic\" style=\"background:\(escape(app.color))\">\(escape(app.glyph))</div><span>\(escape(app.name))</span></a>"
            }
        }
        html += "</div>"
        if !isPrivate && !top.isEmpty {
            html += "<div class=\"head\"><h2>Más visitados</h2></div><div class=\"card\">"
            for item in top { html += siteRow(item) }
            html += "</div>"
        }
        if !isPrivate && !recent.isEmpty {
            html += "<div class=\"head\"><h2>Recientes</h2></div><div class=\"card\">"
            for item in recent { html += siteRow(item) }
            html += "</div>"
        }
        html += "<p class=\"note\">Los datos de navegación se guardan solo en este dispositivo.<br><a class=\"footlink\" href=\"mailto:\(CommentMail.contactEmail)?subject=Navegador%20M%C3%B3vil\">¿Sugerencias? Escríbeme al privado</a></p></div><script>"
        html += "function buscar(){var q=document.getElementById('q').value.trim();if(!q)return false;"
        html += "location.href='/search?q='+encodeURIComponent(q);return false;}"
        html += "</script></body></html>"
        return html
    }

    private static func siteRow(_ item: HistoryEntry) -> String {
        let title = item.title.isEmpty ? UrlUtils.prettyURL(item.url) : item.title
        let initial = UrlUtils.initialFor(title)
        let color = Catalog.gradientColor(for: item.url)
        return "<a class=\"row\" href=\"\(escape(item.url))\"><div class=\"av\" style=\"background:\(color)\">\(escape(initial))</div><div class=\"rt\"><b>\(escape(title))</b><small>\(escape(UrlUtils.prettyURL(item.url)))</small></div></a>"
    }

    static func errorPage(title: String, message: String, detail: String) -> String {
        var html = "<!doctype html><html lang=\"es\"><head><meta charset=\"utf-8\">"
        html += "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><title>\(escape(title))</title><style>"
        html += "*{box-sizing:border-box}body{margin:0;font-family:-apple-system,BlinkMacSystemFont,'SF Pro Text','Segoe UI',sans-serif;background:var(--bg);color:var(--text);display:flex;align-items:center;justify-content:center;min-height:100vh;padding:24px}"
        html += ":root{--bg:#F3F5FA;--text:#111827}@media (prefers-color-scheme: dark){:root{--bg:#0E1118;--text:#F3F5FA}.card{background:#181D28}.detail{background:#242B39;color:#AAB2C2}}"
        html += ".card{background:#fff;border-radius:20px;padding:28px 22px;max-width:360px;width:100%;text-align:center;box-shadow:0 4px 24px rgba(17,24,39,.12)}"
        html += ".ico{width:60px;height:60px;border-radius:50%;background:#FDECEC;color:#DC3D43;font-size:30px;font-weight:700;display:flex;align-items:center;justify-content:center;margin:0 auto 16px}"
        html += "h1{font-size:19px;margin:0 0 8px}p{font-size:14px;line-height:1.5;color:#6B7280;margin:0 0 16px}"
        html += ".detail{font-size:12px;color:#8A93A6;background:#EDF0F7;border-radius:10px;padding:9px 10px;margin-bottom:18px;word-break:break-word}"
        html += "a{display:block;text-decoration:none;border-radius:14px;padding:13px;font-weight:700;font-size:14px;margin-top:10px}"
        html += ".btn{background:#3566F0;color:#fff}.btn2{background:#E8EFFF;color:#2B5CE0}"
        html += "</style></head><body><div class=\"card\"><div class=\"ico\">!</div>"
        html += "<h1>\(escape(title))</h1><p>\(escape(message))</p>"
        if !detail.isEmpty { html += "<div class=\"detail\">\(escape(detail))</div>" }
        html += "<a class=\"btn\" href=\"/retry\">Reintentar</a><a class=\"btn2\" href=\"/home\">Ir a la página de inicio</a>"
        html += "</div></body></html>"
        return html
    }

    static func describe(_ error: Error) -> (title: String, message: String) {
        let code = (error as NSError).code
        if (error as NSError).domain == NSURLErrorDomain {
            switch code {
            case NSURLErrorCannotFindHost:
                return ("No se encontró el servidor", "Comprueba que el nombre del sitio esté bien escrito y que tengas conexión.")
            case NSURLErrorNotConnectedToInternet:
                return ("Sin conexión a Internet", "Comprueba tu conexión Wi‑Fi o de datos móviles e inténtalo de nuevo.")
            case NSURLErrorTimedOut:
                return ("El sitio tardó demasiado en responder", "Comprueba tu conexión e inténtalo de nuevo.")
            case NSURLErrorCannotConnectToHost:
                return ("No se puede conectar con el sitio", "El servidor rechazó la conexión o no está disponible.")
            case NSURLErrorSecureConnectionFailed, NSURLErrorServerCertificateUntrusted, NSURLErrorServerCertificateHasBadDate,
                 NSURLErrorServerCertificateNotYetValid, NSURLErrorServerCertificateHasUnknownRoot:
                return ("Conexión no segura", "No se pudo establecer una conexión segura con este sitio.")
            case NSURLErrorUnsupportedURL, NSURLErrorBadURL:
                return ("Dirección no válida", "La dirección escrita no es correcta. Revísala e inténtalo de nuevo.")
            case NSURLErrorHTTPTooManyRedirects:
                return ("Demasiadas redirecciones", "El sitio redirige la página demasiadas veces.")
            default:
                break
            }
        }
        return ("No se pudo cargar la página", "Comprueba tu conexión a Internet e inténtalo de nuevo.")
    }
}
