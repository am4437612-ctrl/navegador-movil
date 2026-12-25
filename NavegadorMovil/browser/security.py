"""Seguridad del navegador: bloqueo de rastreadores, HTTPS, permisos y panel.

La parte funcional son dos piezas:

* ``SecurityInterceptor``: interceptor de red de Qt WebEngine que bloquea anuncios y
  rastreadores, aplica la lista de bloqueo del usuario, sube las navegaciones
  ``http://`` a ``https://`` y añade las cabeceras DNT/GPC.
* ``SecurityPanel``: panel «Seguridad» con los interruptores, la lista de bloqueo
  propia y los permisos de sitios recordados.
"""

from __future__ import annotations

import ipaddress
import json
import re
import threading
from urllib.parse import urlsplit

from PySide6.QtCore import QUrl, Qt, Signal
from PySide6.QtWebEngineCore import QWebEngineUrlRequestInfo, QWebEngineUrlRequestInterceptor
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from . import icons
from .panels import FullPageOverlay
from .urlutils import host_of
from .widgets import (
    ElidedLabel,
    ToggleSettingRow,
    clear_layout,
    hline,
    icon_button,
    text_button,
)

# =========================================================================== #
# Datos y funciones puras (probadas en tests/test_security.py)
# =========================================================================== #

# Anuncios, analítica y rastreadores conocidos. Se bloquean el dominio y sus subdominios.
TRACKER_DOMAINS: tuple[str, ...] = (
    # Google: anuncios y analítica
    "doubleclick.net",
    "googlesyndication.com",
    "googleadservices.com",
    "googletagmanager.com",
    "googletagservices.com",
    "google-analytics.com",
    "adservice.google.com",
    "ads.google.com",
    "2mdn.net",
    # Meta y otras redes publicitarias
    "facebook.net",
    "adsrvr.org",
    "adnxs.com",
    "rubiconproject.com",
    "pubmatic.com",
    "criteo.com",
    "criteo.net",
    "taboola.com",
    "outbrain.com",
    "smartadserver.com",
    "casalemedia.com",
    "openx.net",
    "adroll.com",
    "adsafeprotected.com",
    "moatads.com",
    "bat.bing.com",
    # Analítica y seguimiento de usuarios
    "scorecardresearch.com",
    "quantserve.com",
    "hotjar.com",
    "mixpanel.com",
    "segment.io",
    "segment.com",
    "fullstory.com",
    "mouseflow.com",
    "crazyegg.com",
    "clarity.ms",
    "amplitude.com",
    "branch.io",
    "adjust.com",
    "appsflyer.com",
    # Redes sociales (píxeles y anuncios)
    "ads-twitter.com",
    "analytics.twitter.com",
    "ads.linkedin.com",
    "snap.licdn.com",
    "analytics.tiktok.com",
)

# Texto en español de cada tipo de permiso de Qt WebEngine.
PERMISSION_TEXT: dict[str, str] = {
    "Geolocation": "usar tu ubicación",
    "MediaAudioCapture": "usar tu micrófono",
    "MediaVideoCapture": "usar tu cámara",
    "MediaAudioVideoCapture": "usar tu cámara y tu micrófono",
    "DesktopVideoCapture": "compartir tu pantalla",
    "DesktopAudioVideoCapture": "compartir tu pantalla y tu audio",
    "Notifications": "enviarte notificaciones",
    "ClipboardReadWrite": "leer y escribir en el portapapeles",
    "LocalFontsAccess": "acceder a las fuentes instaladas en tu equipo",
    "MouseLock": "bloquear el puntero del ratón",
}

_DOMAIN_RE = re.compile(
    r"^(?=.{4,253}$)([a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+"
    r"(?:[a-z]{2,63}|xn--[a-z0-9-]{2,59})$"
)


def is_ip_literal(host: str) -> bool:
    """True si el texto es una dirección IPv4 o IPv6 (con o sin corchetes)."""
    try:
        ipaddress.ip_address((host or "").strip().strip("[]"))
    except ValueError:
        return False
    return True


def is_local_host(host: str) -> bool:
    """True para localhost, dominios locales (.local/.internal) e IPs."""
    h = (host or "").strip().lower().rstrip(".")
    if not h:
        return False
    if h == "localhost" or h.endswith((".localhost", ".local", ".internal")):
        return True
    return is_ip_literal(h)


def host_matches(host: str, domains) -> bool:
    """True si ``host`` es un dominio de la lista o un subdominio suyo."""
    h = (host or "").strip().lower().rstrip(".")
    if not h:
        return False
    for domain in domains:
        d = (domain or "").strip().lower().rstrip(".")
        if d and (h == d or h.endswith("." + d)):
            return True
    return False


def is_blocked_host(host: str, builtin: bool = True, custom=()) -> tuple[bool, str]:
    """Devuelve (bloqueado, motivo), con motivo ``'custom'``, ``'tracker'`` o ``''``.

    La lista propia tiene prioridad sobre la lista integrada.
    """
    if host_matches(host, custom):
        return True, "custom"
    if builtin and host_matches(host, TRACKER_DOMAINS):
        return True, "tracker"
    return False, ""


def upgrade_https_url(url: str, enabled: bool) -> str | None:
    """Devuelve la URL ``https://`` equivalente si hay que subirla; si no, ``None``.

    Solo se suben conexiones ``http://`` a hosts públicos: localhost, dominios
    locales e IPs se dejan tal cual para no romper servidores locales o de la red.
    """
    if not enabled or not url:
        return None
    try:
        parts = urlsplit(url)
    except ValueError:
        return None
    if parts.scheme.lower() != "http" or not parts.netloc:
        return None
    host = parts.hostname or ""
    if not host or is_local_host(host):
        return None
    return "https://" + url[len("http://"):]


def normalize_block_domain(text: str) -> str | None:
    """Convierte lo escrito en un dominio para bloquear; ``None`` si no es válido.

    Acepta ``ejemplo.com``, ``www.ejemplo.com``, ``https://ejemplo.com/ruta`` o
    ``ejemplo.com:8080`` y devuelve el dominio en minúsculas sin ``www.``.
    """
    raw = (text or "").strip().lower()
    if not raw or any(ch.isspace() for ch in raw):
        return None
    if "://" in raw:
        try:
            host = urlsplit(raw).hostname or ""
        except ValueError:
            return None
    else:
        raw = raw.split("/", 1)[0].split("?", 1)[0].split("#", 1)[0]
        host = raw.rsplit("@", 1)[-1]
        if host.startswith("["):
            return None
        host = host.split(":", 1)[0]
    host = host.strip(".")
    if host.startswith("www."):
        host = host[4:]
    if not _DOMAIN_RE.match(host):
        return None
    return host


def parse_blocklist(raw: str | None) -> list[str]:
    """Lee la lista de dominios bloqueados guardada como JSON en los ajustes."""
    try:
        data = json.loads(raw or "[]")
    except (TypeError, ValueError):
        return []
    if not isinstance(data, list):
        return []
    result: list[str] = []
    for item in data:
        if not isinstance(item, str):
            continue
        domain = normalize_block_domain(item)
        if domain and domain not in result:
            result.append(domain)
    return result


def describe_https(host: str) -> str:
    """Texto corto para el estado del candado de la barra de direcciones."""
    return host or "la página"


def permission_choice(parent: QWidget | None, title: str, text: str) -> str:
    """Pregunta por un permiso. Devuelve ``'always'``, ``'once'`` o ``'block'``.

    La opción predeterminada (Intro y Esc) es bloquear siempre.
    """
    box = QMessageBox(parent)
    box.setWindowTitle(title)
    box.setIcon(QMessageBox.Icon.NoIcon)
    box.setText(text)
    box.setTextFormat(Qt.TextFormat.PlainText)
    allow_always = box.addButton("Permitir siempre", QMessageBox.ButtonRole.AcceptRole)
    allow_once = box.addButton("Solo esta vez", QMessageBox.ButtonRole.ActionRole)
    block_always = box.addButton("Bloquear siempre", QMessageBox.ButtonRole.RejectRole)
    box.setDefaultButton(block_always)
    box.setEscapeButton(block_always)
    box.exec()
    clicked = box.clickedButton()
    if clicked is allow_always:
        return "always"
    if clicked is allow_once:
        return "once"
    return "block"


# =========================================================================== #
# Interceptor de red
# =========================================================================== #

class SecurityInterceptor(QWebEngineUrlRequestInterceptor):
    """Interceptor de Qt WebEngine con las protecciones activas.

    ``interceptRequest`` puede ejecutarse en el hilo de E/S de Chromium: la
    configuración se guarda en atributos protegidos por un candado y los avisos
    al interfaz salen por la señal ``blocked`` (Qt la entrega en el hilo principal).
    """

    #: (host bloqueado, motivo: "tracker" | "custom", url completa)
    blocked = Signal(str, str, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._lock = threading.Lock()
        self._builtin = True
        self._https_only = True
        self._dnt = True
        self._custom: tuple[str, ...] = ()

    def configure(
        self,
        *,
        block_trackers: bool,
        https_only: bool,
        send_dnt: bool,
        blocklist,
    ) -> None:
        with self._lock:
            self._builtin = bool(block_trackers)
            self._https_only = bool(https_only)
            self._dnt = bool(send_dnt)
            self._custom = tuple(blocklist or ())

    def interceptRequest(self, info: QWebEngineUrlRequestInfo) -> None:  # noqa: N802
        try:
            url = info.requestUrl()
            scheme = url.scheme().lower()
            if scheme not in ("http", "https"):
                return
            with self._lock:
                builtin = self._builtin
                https_only = self._https_only
                dnt = self._dnt
                custom = self._custom

            if dnt:
                info.setHttpHeader(b"DNT", b"1")
                info.setHttpHeader(b"Sec-GPC", b"1")

            host = url.host().lower()
            is_blocked, reason = is_blocked_host(host, builtin, custom)
            if is_blocked:
                info.block(True)
                try:
                    self.blocked.emit(host, reason, url.toString())
                except RuntimeError:
                    pass
                return

            if https_only and scheme == "http":
                RT = QWebEngineUrlRequestInfo.ResourceType
                if info.resourceType() in (RT.ResourceTypeMainFrame, RT.ResourceTypeNavigationPreloadMainFrame):
                    target = upgrade_https_url(url.toString(), True)
                    if target:
                        info.redirect(QUrl(target))
        except Exception:
            # Un fallo del interceptor nunca debe tumbar la navegación.
            pass


# =========================================================================== #
# Panel «Seguridad»
# =========================================================================== #

class SecurityPanel(FullPageOverlay):
    """Panel de seguridad: estado, interruptores, lista de bloqueo y permisos."""

    settingChanged = Signal(str, bool)
    blocklistAddRequested = Signal(str)
    blocklistRemoveRequested = Signal(str)
    permissionRevoked = Signal(str, str)
    clearPermissionsRequested = Signal()

    _TOGGLES: tuple[tuple[str, str, str, str], ...] = (
        (
            "block_trackers",
            "shield",
            "Bloquear rastreadores y anuncios",
            "Impide cargar anuncios, analítica y rastreadores conocidos (DoubleClick, Google Analytics, "
            "Criteo, Facebook Pixel…).",
        ),
        (
            "https_only",
            "lock",
            "HTTPS obligatorio",
            "Convierte las direcciones http:// en https:// antes de conectarse. No afecta a localhost, "
            "IPs ni dominios locales.",
        ),
        (
            "send_dnt",
            "eye_off",
            "Enviar Do Not Track",
            "Pide a los sitios que no te sigan con las cabeceras DNT y Global Privacy Control. Algunos "
            "sitios lo ignoran.",
        ),
        (
            "clear_on_exit",
            "trash",
            "Borrar cookies y caché al salir",
            "Al cerrar la aplicación se borran las cookies, la caché y los datos de los sitios (incluido "
            "el almacenamiento local). Tendrás que volver a iniciar sesión.",
        ),
    )

    def __init__(self, parent: QWidget | None = None):
        super().__init__("Seguridad", parent)

        self.clear_perm_btn = text_button("Revocar todos", danger=True)
        self.clear_perm_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.clear_perm_btn.clicked.connect(self.clearPermissionsRequested.emit)
        self.add_header_action(self.clear_perm_btn)

        self.scroll = QScrollArea()
        self.scroll.setObjectName("panelScroll")
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.viewport().setAutoFillBackground(False)
        content = QWidget()
        content.setObjectName("panelContent")
        content.setAutoFillBackground(False)
        self.form = QVBoxLayout(content)
        self.form.setContentsMargins(16, 10, 16, 28)
        self.form.setSpacing(8)
        self.scroll.setWidget(content)
        self.body.addWidget(self.scroll, 1)

        self._build_summary()
        self._build_toggles()
        self._build_blocklist()
        self._build_permissions()
        self.form.addStretch(1)

    # ------------------------------------------------------------------ #
    # Construcción
    # ------------------------------------------------------------------ #
    def _section(self, text: str) -> None:
        label = QLabel(text.upper())
        label.setObjectName("sectionLabel")
        label.setContentsMargins(4, 12, 0, 0)
        self.form.addWidget(label)

    @staticmethod
    def _card() -> tuple[QFrame, QVBoxLayout]:
        card = QFrame()
        card.setObjectName("settingsCard")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(6)
        return card, layout

    @staticmethod
    def _hint(text: str) -> QLabel:
        hint = QLabel(text)
        hint.setObjectName("settingHint")
        hint.setWordWrap(True)
        return hint

    def _build_summary(self) -> None:
        self.summary_card = QFrame()
        self.summary_card.setObjectName("securitySummary")
        self.summary_card.setProperty("level", "high")
        layout = QHBoxLayout(self.summary_card)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(14)

        self.summary_badge = QLabel()
        self.summary_badge.setObjectName("securityBadge")
        self.summary_badge.setFixedSize(52, 52)
        self.summary_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icons.apply_icon(self.summary_badge, "shield", "success", 28)

        texts = QVBoxLayout()
        texts.setContentsMargins(0, 0, 0, 0)
        texts.setSpacing(3)
        self.summary_title = QLabel("Protección alta")
        self.summary_title.setObjectName("securityTitle")
        self.summary_sub = QLabel("")
        self.summary_sub.setObjectName("securitySub")
        self.summary_sub.setWordWrap(True)
        texts.addWidget(self.summary_title)
        texts.addWidget(self.summary_sub)

        layout.addWidget(self.summary_badge, 0, Qt.AlignmentFlag.AlignVCenter)
        layout.addLayout(texts, 1)
        self.form.addWidget(self.summary_card)

    def _build_toggles(self) -> None:
        self._section("Protección")
        card, layout = self._card()
        layout.setContentsMargins(2, 2, 2, 2)
        layout.setSpacing(0)
        self.toggles: dict[str, ToggleSettingRow] = {}
        for index, (key, icon_name, title, hint) in enumerate(self._TOGGLES):
            if index:
                layout.addWidget(hline())
            row = ToggleSettingRow(icon_name, title, hint)
            row.changed.connect(lambda checked, k=key: self.settingChanged.emit(k, bool(checked)))
            layout.addWidget(row)
            self.toggles[key] = row
        self.form.addWidget(card)

    def _build_blocklist(self) -> None:
        self._section("Lista de bloqueo")
        card, layout = self._card()
        layout.addWidget(
            self._hint("Bloquea también los dominios que añadas aquí, incluidos sus subdominios.")
        )
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(8)
        self.block_edit = QLineEdit()
        self.block_edit.setObjectName("formInput")
        self.block_edit.setPlaceholderText("ejemplo.com")
        self.block_edit.returnPressed.connect(self._submit_block)
        block_btn = QPushButton("Bloquear")
        block_btn.setObjectName("primaryButton")
        block_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        block_btn.clicked.connect(self._submit_block)
        row.addWidget(self.block_edit, 1)
        row.addWidget(block_btn)
        layout.addLayout(row)
        self.block_error = QLabel("")
        self.block_error.setObjectName("settingError")
        self.block_error.setWordWrap(True)
        self.block_error.hide()
        layout.addWidget(self.block_error)
        self.block_list_layout = QVBoxLayout()
        self.block_list_layout.setContentsMargins(0, 2, 0, 0)
        self.block_list_layout.setSpacing(0)
        layout.addLayout(self.block_list_layout)
        self.form.addWidget(card)

    def _build_permissions(self) -> None:
        self._section("Permisos de sitios")
        card, layout = self._card()
        layout.addWidget(
            self._hint(
                "Cuando eliges «Permitir siempre» o «Bloquear siempre» para un sitio, la decisión se "
                "recuerda aquí. Puedes revocarla cuando quieras."
            )
        )
        self.perm_list_layout = QVBoxLayout()
        self.perm_list_layout.setContentsMargins(0, 2, 0, 0)
        self.perm_list_layout.setSpacing(0)
        layout.addLayout(self.perm_list_layout)
        self.form.addWidget(card)

    # ------------------------------------------------------------------ #
    # Datos
    # ------------------------------------------------------------------ #
    def refresh(self, state: dict) -> None:
        """Actualiza el panel con el estado que envía MainWindow."""
        block_trackers = bool(state.get("block_trackers"))
        https_only = bool(state.get("https_only"))
        for key, row in self.toggles.items():
            row.setChecked(bool(state.get(key)))

        blocked = int(state.get("blocked_session", 0) or 0)
        if block_trackers and https_only:
            level, title, icon_role = "high", "Protección alta", "success"
            detail = "Bloqueo de rastreadores y HTTPS obligatorio activos."
        elif block_trackers or https_only:
            level, title, icon_role = "medium", "Protección media", "amber"
            detail = "Activa el bloqueo de rastreadores y HTTPS obligatorio para una protección completa."
        else:
            level, title, icon_role = "low", "Protección baja", "danger"
            detail = "El bloqueo de rastreadores y HTTPS obligatorio están desactivados."
        if blocked:
            blocked_text = (
                f"{blocked} solicitud bloqueada en esta sesión."
                if blocked == 1
                else f"{blocked} solicitudes bloqueadas en esta sesión."
            )
        else:
            blocked_text = "Aún no se ha bloqueado ninguna solicitud en esta sesión."
        self.summary_card.setProperty("level", level)
        style = self.summary_card.style()
        if style is not None:
            style.unpolish(self.summary_card)
            style.polish(self.summary_card)
        self.summary_card.update()
        icons.apply_icon(self.summary_badge, "shield", icon_role, 28)
        self.summary_title.setText(title)
        self.summary_sub.setText(f"{detail} {blocked_text}")

        self._rebuild_blocklist(list(state.get("blocklist") or []))
        permissions = list(state.get("permissions") or [])
        self._rebuild_permissions(permissions)
        self.clear_perm_btn.setVisible(bool(permissions))

    def _rebuild_blocklist(self, domains: list[str]) -> None:
        clear_layout(self.block_list_layout)
        if not domains:
            empty = QLabel("No has bloqueado ningún dominio todavía.")
            empty.setObjectName("emptyHint")
            empty.setWordWrap(True)
            self.block_list_layout.addWidget(empty)
            return
        for index, domain in enumerate(domains):
            if index:
                self.block_list_layout.addWidget(hline())
            row = QWidget()
            row.setObjectName("simpleRow")
            hl = QHBoxLayout(row)
            hl.setContentsMargins(4, 4, 2, 4)
            hl.setSpacing(10)
            icon = QLabel()
            icon.setFixedSize(22, 22)
            icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
            icons.apply_icon(icon, "ban", "danger", 18)
            name = ElidedLabel(domain, objectName="listTitle")
            remove = icon_button("trash", "muted", 16, 32, "rowButton", f"Desbloquear {domain}")
            remove.clicked.connect(lambda _checked=False, d=domain: self.blocklistRemoveRequested.emit(d))
            hl.addWidget(icon)
            hl.addWidget(name, 1)
            hl.addWidget(remove)
            self.block_list_layout.addWidget(row)

    def _rebuild_permissions(self, permissions: list[dict]) -> None:
        clear_layout(self.perm_list_layout)
        if not permissions:
            empty = QLabel(
                "Aún no hay permisos recordados. Cuando elijas «Permitir siempre» o «Bloquear siempre» "
                "aparecerán aquí."
            )
            empty.setObjectName("emptyHint")
            empty.setWordWrap(True)
            self.perm_list_layout.addWidget(empty)
            return
        for index, item in enumerate(permissions):
            if index:
                self.perm_list_layout.addWidget(hline())
            origin = str(item.get("origin") or "")
            permission = str(item.get("permission") or "")
            allow = item.get("decision") == "allow"
            row = QWidget()
            row.setObjectName("simpleRow")
            hl = QHBoxLayout(row)
            hl.setContentsMargins(4, 4, 2, 4)
            hl.setSpacing(10)
            icon = QLabel()
            icon.setFixedSize(22, 22)
            icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
            icons.apply_icon(icon, "check" if allow else "ban", "success" if allow else "danger", 18)
            texts = QVBoxLayout()
            texts.setContentsMargins(0, 0, 0, 0)
            texts.setSpacing(1)
            title = ElidedLabel(host_of(origin) or origin or "Sitio", objectName="listTitle")
            action = PERMISSION_TEXT.get(permission, permission)
            sub = ElidedLabel(
                f"{'Permitido' if allow else 'Bloqueado'}: {action}",
                objectName="listSub",
            )
            texts.addWidget(title)
            texts.addWidget(sub)
            remove = icon_button("trash", "muted", 16, 32, "rowButton", "Revocar permiso")
            remove.clicked.connect(
                lambda _checked=False, o=origin, p=permission: self.permissionRevoked.emit(o, p)
            )
            hl.addWidget(icon)
            hl.addLayout(texts, 1)
            hl.addWidget(remove)
            self.perm_list_layout.addWidget(row)

    # ------------------------------------------------------------------ #
    # Acciones
    # ------------------------------------------------------------------ #
    def on_open(self) -> None:
        self.block_edit.clear()
        self.block_error.hide()
        self.scroll.verticalScrollBar().setValue(0)

    def _submit_block(self) -> None:
        domain = normalize_block_domain(self.block_edit.text())
        if domain is None:
            self.block_error.setText("Introduce un dominio válido, por ejemplo ejemplo.com.")
            self.block_error.show()
            return
        self.block_error.hide()
        self.block_edit.clear()
        self.blocklistAddRequested.emit(domain)
