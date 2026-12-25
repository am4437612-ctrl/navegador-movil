"""Utilidades para interpretar direcciones, mostrar URLs y formatear datos."""

from __future__ import annotations

import datetime as _dt
import json
import re
import time
from urllib.parse import quote_plus, unquote, urlsplit

from .config import SEARCH_ENGINES

_SCHEME_RE = re.compile(r"^([a-zA-Z][a-zA-Z0-9+.\-]*):")

MONTHS = [
    "enero", "febrero", "marzo", "abril", "mayo", "junio",
    "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
]
MONTHS_SHORT = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sept", "oct", "nov", "dic"]
WEEKDAYS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]

# Paleta de degradados para avatares y tarjetas de pestañas.
GRADIENTS: list[tuple[str, str]] = [
    ("#4F7CFF", "#7C5CFF"),
    ("#FF6B6B", "#FF9F43"),
    ("#12B886", "#20C997"),
    ("#845EF7", "#B197FC"),
    ("#339AF0", "#22B8CF"),
    ("#F06595", "#F783AC"),
    ("#F59F00", "#FFD43B"),
    ("#20A4F3", "#3B5BDB"),
    ("#0CA678", "#66D9E8"),
    ("#E64980", "#BE4BDB"),
]


# --------------------------------------------------------------------------- #
# Detección y normalización de direcciones
# --------------------------------------------------------------------------- #

def _valid_label(label: str) -> bool:
    return (
        1 <= len(label) <= 63
        and label[0].isalnum()
        and label[-1].isalnum()
        and all(ch.isalnum() or ch == "-" for ch in label)
    )


def _valid_tld(tld: str) -> bool:
    low = tld.lower()
    if low.startswith("xn--"):
        return 4 < len(low) <= 63 and all(ch.isalnum() or ch == "-" for ch in low[4:]) and low[-1].isalnum()
    return len(tld) >= 2 and all(ch.isalpha() for ch in tld)


def _is_ipv4(host: str) -> bool:
    parts = host.split(".")
    if len(parts) != 4:
        return False
    for part in parts:
        if not part.isdigit() or len(part) > 3:
            return False
        if int(part) > 255:
            return False
    return True


def _is_ipv6_literal(host: str) -> bool:
    if not (host.startswith("[") and host.endswith("]")):
        return False
    inner = host[1:-1]
    if ":" not in inner:
        return False
    import socket
    try:
        socket.inet_pton(socket.AF_INET6, inner)
        return True
    except OSError:
        return False


def _split_host_port(hostport: str) -> tuple[str, str | None] | None:
    if hostport.startswith("["):
        m = re.match(r"^(\[[^\]]+\])(?::(\d{1,5}))?$", hostport)
        if not m:
            return None
        host, port = m.group(1), m.group(2)
    else:
        if hostport.count(":") > 1:
            return None
        if ":" in hostport:
            host, port = hostport.rsplit(":", 1)
        else:
            host, port = hostport, None
    if not host:
        return None
    if port is not None:
        if not port.isdigit() or not (0 < int(port) <= 65535):
            return None
    return host, port


def _classify_host(text: str) -> str | None:
    """Devuelve 'local' (localhost/IP), 'domain' o None si no parece un host."""
    hostpart = re.split(r"[/?#]", text, 1)[0]
    if not hostpart or "@" in hostpart:
        return None
    parsed = _split_host_port(hostpart)
    if not parsed:
        return None
    host, _port = parsed
    host = host.rstrip(".")
    if not host:
        return None
    low = host.lower()
    if low == "localhost" or low.endswith(".localhost"):
        return "local"
    if host.startswith("["):
        return "local" if _is_ipv6_literal(host) else None
    if _is_ipv4(host):
        return "local"
    labels = host.split(".")
    if len(labels) < 2:
        return None
    if any(not lab for lab in labels):
        return None
    if not all(_valid_label(lab) for lab in labels[:-1]):
        return None
    if not _valid_tld(labels[-1]):
        return None
    return "domain"


def search_url(query: str, engine: str = "google") -> str:
    info = SEARCH_ENGINES.get(engine) or SEARCH_ENGINES["google"]
    return info["url"].format(q=quote_plus(query.strip()))


def normalize_input(text: str, engine: str = "google") -> str | None:
    """Convierte lo escrito en la barra de direcciones en una URL o una búsqueda.

    - Respeta URLs http(s):// y file://
    - Añade http:// a localhost/IPs y https:// a dominios
    - Convierte cualquier otra cosa (frases, palabras sueltas) en una búsqueda
    """
    text = (text or "").strip()
    if not text:
        return None
    if any(ch.isspace() for ch in text):
        return search_url(text, engine)
    m = _SCHEME_RE.match(text)
    if m:
        scheme = m.group(1).lower()
        if scheme in ("http", "https"):
            try:
                if urlsplit(text).netloc:
                    return text
            except ValueError:
                pass
            return search_url(text, engine)
        if scheme == "file":
            return text
        if scheme == "about" and text.lower() == "about:blank":
            return "about:blank"
        kind = _classify_host(text)
        if kind == "local":
            return "http://" + text
        if kind == "domain":
            return "https://" + text
        return search_url(text, engine)
    if text.startswith("//"):
        try:
            if urlsplit("https:" + text).netloc:
                return "https:" + text
        except ValueError:
            pass
        return search_url(text, engine)
    kind = _classify_host(text)
    if kind == "local":
        return "http://" + text
    if kind == "domain":
        return "https://" + text
    return search_url(text, engine)


def normalize_url_only(text: str) -> str | None:
    """Como normalize_input pero solo acepta direcciones (sin búsqueda)."""
    text = (text or "").strip()
    if not text or any(ch.isspace() for ch in text):
        return None
    m = _SCHEME_RE.match(text)
    if m:
        scheme = m.group(1).lower()
        if scheme in ("http", "https"):
            try:
                return text if urlsplit(text).netloc else None
            except ValueError:
                return None
        if scheme == "file":
            return text
        kind = _classify_host(text)
        if kind == "local":
            return "http://" + text
        if kind == "domain":
            return "https://" + text
        return None
    if text.startswith("//"):
        try:
            return "https:" + text if urlsplit("https:" + text).netloc else None
        except ValueError:
            return None
    kind = _classify_host(text)
    if kind == "local":
        return "http://" + text
    if kind == "domain":
        return "https://" + text
    return None


def parse_homepage(text: str) -> str | None:
    """Interpreta el valor de la página de inicio. Devuelve 'start' o una URL."""
    t = (text or "").strip()
    if not t or t.lower() in ("inicio", "start", "home", "página de inicio", "pagina de inicio"):
        return "start"
    return normalize_url_only(t)


def homepage_url(homepage_setting: str) -> str | None:
    """URL a cargar como inicio, o None para la página de inicio integrada."""
    if not homepage_setting or homepage_setting == "start":
        return None
    return normalize_url_only(homepage_setting)


# --------------------------------------------------------------------------- #
# Presentación de URLs
# --------------------------------------------------------------------------- #

def _decode_host(host: str) -> str:
    try:
        return host.encode("ascii").decode("idna")
    except Exception:
        return host


def is_web_url(url: str) -> bool:
    """True para URLs que se muestran en el visor web (http, https, file)."""
    if not url:
        return False
    try:
        p = urlsplit(url)
    except ValueError:
        return False
    scheme = p.scheme.lower()
    if scheme in ("http", "https"):
        return bool(p.netloc)
    return scheme == "file"


def is_recordable_url(url: str) -> bool:
    """Solo las páginas http(s) se guardan en el historial."""
    if not url:
        return False
    try:
        p = urlsplit(url)
    except ValueError:
        return False
    return p.scheme.lower() in ("http", "https") and bool(p.netloc)


def pretty_url(url: str) -> str:
    """URL corta y legible para la barra de direcciones."""
    if not url:
        return ""
    try:
        p = urlsplit(url)
    except ValueError:
        return url
    scheme = p.scheme.lower()
    if scheme in ("http", "https"):
        netloc = p.netloc
        if "@" in netloc:
            netloc = netloc.rsplit("@", 1)[1]
        host = _decode_host(netloc.lower())
        if host.startswith("www."):
            host = host[4:]
        path = p.path or ""
        if path in ("", "/"):
            path = ""
        else:
            if path.endswith("/") and len(path) > 1:
                path = path[:-1]
            path = unquote(path)
        result = host + path
        if p.query:
            result += "?" + p.query
        if p.fragment:
            result += "#" + p.fragment
        return result
    if scheme == "file":
        path = unquote(p.path)
        if re.match(r"^/[A-Za-z]:", path):
            path = path[1:]
        return path
    return url


def host_of(url: str) -> str:
    """Dominio visible (sin www) de una URL."""
    if not url:
        return ""
    try:
        p = urlsplit(url)
    except ValueError:
        return ""
    scheme = p.scheme.lower()
    if scheme not in ("http", "https"):
        return "Archivo local" if scheme == "file" else ""
    host = p.hostname or ""
    host = _decode_host(host)
    if host.startswith("www."):
        host = host[4:]
    try:
        port = p.port
    except ValueError:
        port = None
    if port and port not in (80, 443):
        host += f":{port}"
    return host


def gradient_for(text: str) -> tuple[str, str]:
    seed = sum((i + 1) * ord(ch) for i, ch in enumerate(text or "?"))
    return GRADIENTS[seed % len(GRADIENTS)]


def initial_for(text: str) -> str:
    for ch in text or "":
        if ch.isalnum():
            return ch.upper()
    return "•"


def site_initial(url: str, title: str = "") -> str:
    host = host_of(url)
    if host and host != "Archivo local":
        for ch in host:
            if ch.isalnum():
                return ch.upper()
    if title:
        return initial_for(title)
    return "•"


# --------------------------------------------------------------------------- #
# Formato de fechas, tamaños y sesión
# --------------------------------------------------------------------------- #

def format_bytes(num: int | float | None) -> str:
    if num is None or num < 0:
        return "—"
    value = float(num)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if value < 1024 or unit == "TB":
            if unit == "B":
                return f"{int(value)} B"
            return f"{value:.1f} {unit}".replace(".", ",")
        value /= 1024.0
    return f"{value:.1f} TB"


def day_key(ts: float) -> str:
    return _dt.datetime.fromtimestamp(ts).date().isoformat()


def friendly_time(ts: float, now: float | None = None) -> str:
    dt = _dt.datetime.fromtimestamp(ts)
    now_dt = _dt.datetime.fromtimestamp(now if now is not None else time.time())
    today = now_dt.date()
    day = dt.date()
    if day == today:
        return dt.strftime("%H:%M")
    if (today - day).days == 1:
        return "Ayer"
    if dt.year == now_dt.year:
        return f"{dt.day} {MONTHS_SHORT[dt.month - 1]}"
    return f"{dt.day} {MONTHS_SHORT[dt.month - 1]} {dt.year}"


def date_heading(ts: float, now: float | None = None) -> str:
    dt = _dt.datetime.fromtimestamp(ts)
    now_dt = _dt.datetime.fromtimestamp(now if now is not None else time.time())
    diff = (now_dt.date() - dt.date()).days
    if diff == 0:
        return "Hoy"
    if diff == 1:
        return "Ayer"
    text = f"{WEEKDAYS[dt.weekday()]}, {dt.day} de {MONTHS[dt.month - 1]}"
    if dt.year != now_dt.year:
        text += f" de {dt.year}"
    return text[0].upper() + text[1:]


def load_session(raw: str | None) -> list:
    """Decodifica la sesión guardada: lista de URLs o None (página de inicio)."""
    if not raw:
        return []
    try:
        data = json.loads(raw)
    except (ValueError, TypeError):
        return []
    if not isinstance(data, list):
        return []
    result = []
    for item in data[:15]:
        if item is None:
            result.append(None)
        elif isinstance(item, str) and (is_web_url(item) or item == "about:blank"):
            result.append(item)
    return result
