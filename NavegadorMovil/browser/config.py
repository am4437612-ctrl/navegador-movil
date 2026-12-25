"""Constantes y configuración general de la aplicación."""

from __future__ import annotations

import os
import sys
from pathlib import Path

APP_NAME = "Navegador Móvil"
APP_ID = "NavegadorMovil"
VERSION = "1.2.0"

# Contacto privado y enlaces oficiales (panel Comentarios, Ajustes y web).
CONTACT_EMAIL = "am4437612@gmail.com"
OFFICIAL_SITE = "https://navegador-movil.beacon.host"
YOUTUBE_CHANNEL = "https://www.youtube.com/@NavegadorMovil"

# Comentarios y sugerencias (ver browser/comments.py).
COMMENT_KINDS = ("Sugerencia", "Error", "Pregunta", "Felicitación", "Otro")
COMMENT_MAX_LENGTH = 2000

# Agente de usuario móvil (Android/Chrome) para que los sitios sirvan su versión móvil.
MOBILE_UA = (
    "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36"
)
# Agente de usuario de escritorio (Windows/Chrome).
DESKTOP_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
ACCEPT_LANGUAGE = "es-ES,es;q=0.9,en;q=0.8"

SEARCH_ENGINES: dict[str, dict[str, str]] = {
    "google": {"name": "Google", "url": "https://www.google.com/search?q={q}"},
    "duckduckgo": {"name": "DuckDuckGo", "url": "https://duckduckgo.com/?q={q}"},
    "bing": {"name": "Bing", "url": "https://www.bing.com/search?q={q}"},
    "brave": {"name": "Brave", "url": "https://search.brave.com/search?q={q}"},
    "startpage": {"name": "Startpage", "url": "https://www.startpage.com/sp/search?query={q}"},
    "ecosia": {"name": "Ecosia", "url": "https://www.ecosia.org/search?q={q}"},
}
DEFAULT_SEARCH_ENGINE = "google"

DEFAULT_SETTINGS: dict[str, str] = {
    "search_engine": DEFAULT_SEARCH_ENGINE,
    "homepage": "start",          # "start" o una URL
    "theme": "system",            # system | light | dark
    "desktop_sites": "0",         # "1" = versión de escritorio
    # Seguridad (ver browser/security.py)
    "block_trackers": "1",        # bloquea anuncios y rastreadores conocidos
    "https_only": "1",            # sube las conexiones http:// a https://
    "send_dnt": "1",              # cabeceras Do Not Track y Global Privacy Control
    "clear_on_exit": "0",         # borra cookies y caché al cerrar la app
    "blocklist": "[]",            # lista JSON de dominios bloqueados por el usuario
}

# Permisos por sitio recordados: "allow" | "deny".
PERMISSION_DECISIONS = ("allow", "deny")

# Accesos rápidos históricos: se conservan para bases de datos antiguas y pruebas.
# El catálogo nuevo (APP_CATALOG) es el que se siembra en la tabla `apps`.
DEFAULT_SHORTCUTS: list[tuple[str, str, str, str]] = [
    ("Google", "https://www.google.com", "#4285F4", "G"),
    ("YouTube", "https://www.youtube.com", "#FF0033", "▶"),
    ("Wikipedia", "https://es.wikipedia.org", "#3B3D42", "W"),
    ("WhatsApp", "https://web.whatsapp.com", "#25D366", "wa"),
    ("Instagram", "https://www.instagram.com", "#D62976", "IG"),
    ("X", "https://x.com", "#14171A", "X"),
    ("Mercado Libre", "https://www.mercadolibre.com", "#FFE600", "ML"),
    ("Gmail", "https://mail.google.com", "#EA4335", "M"),
]

# Categorías del catálogo de apps, en el orden en que se muestran.
APP_CATEGORIES: list[str] = [
    "Buscadores",
    "Redes sociales",
    "Mensajería",
    "Vídeo y música",
    "Compras",
    "Productividad",
    "Información",
    "Viajes",
    "Ocio",
]
CUSTOM_APP_CATEGORY = "Personalizada"

# Catálogo de apps web: (nombre, url, categoría, color, glifo, ¿fijada por defecto?).
APP_CATALOG: list[dict[str, object]] = [
    # ------------------------------ Buscadores ------------------------------ #
    {"name": "Google", "url": "https://www.google.com", "category": "Buscadores", "color": "#4285F4", "glyph": "G", "default": True},
    {"name": "DuckDuckGo", "url": "https://duckduckgo.com", "category": "Buscadores", "color": "#DE5833", "glyph": "Dg", "default": False},
    {"name": "Bing", "url": "https://www.bing.com", "category": "Buscadores", "color": "#008373", "glyph": "B", "default": False},
    # ----------------------------- Redes sociales --------------------------- #
    {"name": "Instagram", "url": "https://www.instagram.com", "category": "Redes sociales", "color": "#D62976", "glyph": "IG", "default": True},
    {"name": "X", "url": "https://x.com", "category": "Redes sociales", "color": "#14171A", "glyph": "X", "default": True},
    {"name": "Facebook", "url": "https://www.facebook.com", "category": "Redes sociales", "color": "#1877F2", "glyph": "fb", "default": False},
    {"name": "TikTok", "url": "https://www.tiktok.com", "category": "Redes sociales", "color": "#111111", "glyph": "tt", "default": False},
    {"name": "Reddit", "url": "https://www.reddit.com", "category": "Redes sociales", "color": "#FF4500", "glyph": "R", "default": False},
    {"name": "Pinterest", "url": "https://www.pinterest.com", "category": "Redes sociales", "color": "#E60023", "glyph": "P", "default": False},
    {"name": "LinkedIn", "url": "https://www.linkedin.com", "category": "Redes sociales", "color": "#0A66C2", "glyph": "in", "default": False},
    # ------------------------------ Mensajería ------------------------------ #
    {"name": "WhatsApp", "url": "https://web.whatsapp.com", "category": "Mensajería", "color": "#25D366", "glyph": "wa", "default": True},
    {"name": "Telegram", "url": "https://web.telegram.org/a/", "category": "Mensajería", "color": "#229ED9", "glyph": "tg", "default": False},
    {"name": "Discord", "url": "https://discord.com/app", "category": "Mensajería", "color": "#5865F2", "glyph": "dc", "default": False},
    # --------------------------- Vídeo y música ----------------------------- #
    {"name": "YouTube", "url": "https://www.youtube.com", "category": "Vídeo y música", "color": "#FF0033", "glyph": "▶", "default": True},
    {"name": "Netflix", "url": "https://www.netflix.com", "category": "Vídeo y música", "color": "#E50914", "glyph": "N", "default": False},
    {"name": "Twitch", "url": "https://www.twitch.tv", "category": "Vídeo y música", "color": "#9146FF", "glyph": "Tw", "default": False},
    {"name": "Spotify", "url": "https://open.spotify.com", "category": "Vídeo y música", "color": "#1DB954", "glyph": "Sp", "default": False},
    {"name": "YouTube Music", "url": "https://music.youtube.com", "category": "Vídeo y música", "color": "#FF0000", "glyph": "YT", "default": False},
    # -------------------------------- Compras ------------------------------- #
    {"name": "Mercado Libre", "url": "https://www.mercadolibre.com", "category": "Compras", "color": "#FFE600", "glyph": "ML", "default": True},
    {"name": "Amazon", "url": "https://www.amazon.es", "category": "Compras", "color": "#FF9900", "glyph": "az", "default": False},
    {"name": "eBay", "url": "https://www.ebay.es", "category": "Compras", "color": "#E53238", "glyph": "eB", "default": False},
    {"name": "AliExpress", "url": "https://es.aliexpress.com", "category": "Compras", "color": "#FF4747", "glyph": "AE", "default": False},
    # ----------------------------- Productividad ---------------------------- #
    {"name": "Gmail", "url": "https://mail.google.com", "category": "Productividad", "color": "#EA4335", "glyph": "M", "default": True},
    {"name": "Google Drive", "url": "https://drive.google.com", "category": "Productividad", "color": "#0F9D58", "glyph": "Dr", "default": False},
    {"name": "Google Calendar", "url": "https://calendar.google.com", "category": "Productividad", "color": "#4285F4", "glyph": "31", "default": False},
    {"name": "Outlook", "url": "https://outlook.live.com/mail/", "category": "Productividad", "color": "#0078D4", "glyph": "O", "default": False},
    {"name": "Notion", "url": "https://www.notion.so", "category": "Productividad", "color": "#111111", "glyph": "N", "default": False},
    {"name": "GitHub", "url": "https://github.com", "category": "Productividad", "color": "#24292F", "glyph": "GH", "default": False},
    # ------------------------------ Información ----------------------------- #
    {"name": "Wikipedia", "url": "https://es.wikipedia.org", "category": "Información", "color": "#3B3D42", "glyph": "W", "default": True},
    {"name": "Google Maps", "url": "https://www.google.com/maps", "category": "Información", "color": "#34A853", "glyph": "Mp", "default": False},
    {"name": "Google Traductor", "url": "https://translate.google.com", "category": "Información", "color": "#1A73E8", "glyph": "Tr", "default": False},
    {"name": "Google Noticias", "url": "https://news.google.com", "category": "Información", "color": "#4285F4", "glyph": "Gn", "default": False},
    # --------------------------------- Viajes ------------------------------- #
    {"name": "Booking.com", "url": "https://www.booking.com", "category": "Viajes", "color": "#003580", "glyph": "Bk", "default": False},
    {"name": "Airbnb", "url": "https://www.airbnb.es", "category": "Viajes", "color": "#FF5A5F", "glyph": "Ab", "default": False},
    {"name": "Tripadvisor", "url": "https://www.tripadvisor.es", "category": "Viajes", "color": "#00AA6C", "glyph": "TA", "default": False},
    # ---------------------------------- Ocio -------------------------------- #
    {"name": "IMDb", "url": "https://www.imdb.com", "category": "Ocio", "color": "#F5C518", "glyph": "Im", "default": False},
    {"name": "Crunchyroll", "url": "https://www.crunchyroll.com", "category": "Ocio", "color": "#F47521", "glyph": "Cr", "default": False},
]

# Esquemas que se delegan al sistema operativo (no se cargan dentro del navegador).
EXTERNAL_SCHEMES = {
    "mailto", "tel", "sms", "whatsapp", "tg", "intent", "market", "geo",
    "magnet", "bitcoin", "ethereum", "spotify", "zoommtg", "skype", "steam",
}

MAX_RESTORED_TABS = 15
MAX_HISTORY_ROWS = 300
MAX_RECENT_ON_START = 4


def base_data_dir() -> Path:
    """Directorio donde se guardan datos, perfil y caché del navegador."""
    override = os.environ.get("NAVEGADOR_MOVIL_DATA")
    if override:
        return Path(override).expanduser()
    if sys.platform == "win32":
        appdata = os.environ.get("APPDATA")
        base = Path(appdata) if appdata else Path.home() / "AppData" / "Roaming"
        return base / APP_ID
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / APP_ID
    xdg = os.environ.get("XDG_DATA_HOME")
    base = Path(xdg) if xdg else Path.home() / ".local" / "share"
    return base / APP_ID


def default_download_dir() -> Path:
    """Carpeta de descargas del usuario."""
    override = os.environ.get("NAVEGADOR_MOVIL_DOWNLOADS")
    if override:
        return Path(override).expanduser()
    downloads = Path.home() / "Downloads"
    return downloads
