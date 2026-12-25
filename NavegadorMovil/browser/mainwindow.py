"""Ventana principal del navegador: interfaz móvil y lógica de navegación."""

from __future__ import annotations

import json
import shutil
import sqlite3
import time

from PySide6.QtCore import QEvent, QPoint, QSize, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import (
    QColor,
    QGuiApplication,
    QIcon,
    QKeySequence,
    QShortcut,
)
from PySide6.QtWebEngineCore import (
    QWebEngineContextMenuRequest,
    QWebEngineLoadingInfo,
    QWebEnginePage,
    QWebEnginePermission,
    QWebEngineProfile,
    QWebEngineSettings,
)
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QProgressBar,
    QPushButton,
    QStackedLayout,
    QStackedWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from . import icons, theme
from .apps import AppsPanel
from .comments import CommentsPanel
from .config import (
    ACCEPT_LANGUAGE,
    APP_CATALOG,
    APP_NAME,
    DEFAULT_SETTINGS,
    DESKTOP_UA,
    MAX_RESTORED_TABS,
    MOBILE_UA,
    SEARCH_ENGINES,
    VERSION,
    base_data_dir,
    default_download_dir,
)
from .downloads import DownloadManager
from .overlays import MenuSheet, TabsOverlay
from .panels import (
    BookmarksPanel,
    DownloadsPanel,
    HistoryPanel,
    SettingsPanel,
)
from .security import (
    PERMISSION_TEXT,
    SecurityInterceptor,
    SecurityPanel,
    is_local_host,
    normalize_block_domain,
    parse_blocklist,
    permission_choice,
    upgrade_https_url,
)
from .startpage import StartPage
from .storage import Database
from .urlutils import (
    homepage_url,
    host_of,
    is_recordable_url,
    is_web_url,
    load_session,
    normalize_input,
    normalize_url_only,
    pretty_url,
    search_url,
    site_initial,
)
from .webview import MobileWebPage
from .widgets import (
    Toast,
    confirm,
    icon_button,
    repolish_tree,
    set_prop,
)

_SETTING_THEMES = ("light", "dark", "system")
_SECURITY_TOGGLES = ("block_trackers", "https_only", "send_dnt", "clear_on_exit")
_BOOL_SETTINGS = ("desktop_sites", *_SECURITY_TOGGLES)
_PERMISSION_TEXT: dict[str, str] = dict(PERMISSION_TEXT)


def _is_blank_url(value: str | QUrl | None) -> bool:
    if value is None:
        return True
    if isinstance(value, QUrl):
        if value.isEmpty():
            return True
        return value.scheme().lower() == "about" and value.path().lower() in ("", "blank")
    text = str(value).strip()
    return text in ("", "about:blank")


def _ensure_stylesheet(app) -> None:
    """Aplica la hoja de estilos global según el tema activo."""
    app.setStyleSheet(theme.build_qss())


# =========================================================================== #
# Pestañas
# =========================================================================== #

class Tab:
    """Estado de una pestaña: su contenedor, vista web, inicio y error."""

    def __init__(self, tab_id: int, private: bool = False):
        self.id = tab_id
        self.private = private
        self.closed = False

        self.container = QWidget()
        self.container.setObjectName("tabContainer")
        self.stack = QStackedLayout(self.container)
        self.stack.setContentsMargins(0, 0, 0, 0)
        self.stack.setSpacing(0)

        self.view: QWebEngineView | None = None
        self.page: MobileWebPage | None = None
        self.start_page: StartPage | None = None
        self.error_page: ErrorPage | None = None

        self.url: str = ""
        self.title: str = ""
        self.pending_url: str | None = None
        self.loading: bool = False
        self.progress_value: int = 0
        self.zoom: float = 1.0
        self.is_popup: bool = False
        self.navigating_home_start: bool = False
        self.load_error: dict | None = None
        self.error_url: str | None = None
        self.visit_id: int | None = None
        self.last_recorded_url: str | None = None
        self._suppress_url_events: bool = False

    @property
    def showing_start(self) -> bool:
        return self.start_page is not None and self.stack.currentWidget() is self.start_page

    @property
    def showing_error(self) -> bool:
        return self.error_page is not None and self.stack.currentWidget() is self.error_page

    @property
    def display_url(self) -> str:
        """URL que representa a la pestaña ("" si está en la página de inicio)."""
        if self.showing_start:
            return ""
        return self.url


# =========================================================================== #
# Página de error de carga
# =========================================================================== #

class ErrorPage(QWidget):
    retryRequested = Signal()
    homeRequested = Signal()

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("errorPage")
        outer = QVBoxLayout(self)
        outer.setContentsMargins(28, 28, 28, 28)
        outer.setSpacing(0)

        icon_label = QLabel()
        icon_label.setObjectName("emptyIcon")
        icon_label.setFixedSize(76, 76)
        icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icons.apply_icon(icon_label, "alert", "amber", 34)

        self.title_label = QLabel("No se pudo cargar la página")
        self.title_label.setObjectName("emptyTitle")
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.title_label.setWordWrap(True)

        self.message_label = QLabel("")
        self.message_label.setObjectName("emptyText")
        self.message_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.message_label.setWordWrap(True)
        self.message_label.setMaximumWidth(330)

        self.host_label = QLabel("")
        self.host_label.setObjectName("errorHost")
        self.host_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.host_label.setWordWrap(True)
        self.host_label.setMaximumWidth(330)
        self.host_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)

        self.retry_btn = QPushButton("Reintentar")
        self.retry_btn.setObjectName("primaryButton")
        self.retry_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.retry_btn.setMinimumHeight(44)
        self.retry_btn.setMinimumWidth(126)
        self.retry_btn.setIconSize(QSize(17, 17))
        icons.apply_icon(self.retry_btn, "reload", "on_accent", 17)

        self.home_btn = QPushButton("Ir al inicio")
        self.home_btn.setObjectName("secondaryButton")
        self.home_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.home_btn.setMinimumHeight(44)
        self.home_btn.setMinimumWidth(116)

        self.retry_btn.clicked.connect(self.retryRequested.emit)
        self.home_btn.clicked.connect(self.homeRequested.emit)

        buttons = QHBoxLayout()
        buttons.setContentsMargins(0, 0, 0, 0)
        buttons.setSpacing(10)
        buttons.addStretch(1)
        buttons.addWidget(self.retry_btn)
        buttons.addWidget(self.home_btn)
        buttons.addStretch(1)

        outer.addStretch(1)
        outer.addWidget(icon_label, 0, Qt.AlignmentFlag.AlignHCenter)
        outer.addSpacing(16)
        outer.addWidget(self.title_label)
        outer.addSpacing(6)
        outer.addWidget(self.message_label, 0, Qt.AlignmentFlag.AlignHCenter)
        outer.addSpacing(10)
        outer.addWidget(self.host_label, 0, Qt.AlignmentFlag.AlignHCenter)
        outer.addSpacing(22)
        outer.addLayout(buttons)
        outer.addStretch(1)


# =========================================================================== #
# Ventana principal
# =========================================================================== #

class MainWindow(QMainWindow):
    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self._closing = False
        self._db_closed = False
        self._restoring = False
        self._next_tab_id = 1
        self.tabs: list[Tab] = []
        self.active_tab: Tab | None = None
        self._closed_stack: list[str | None] = []
        self._fs_tab: Tab | None = None

        self.setWindowTitle(APP_NAME)
        self.setWindowIcon(QIcon(icons.logo_pixmap(64)))

        # ---------------------- Datos y configuración ---------------------- #
        self.data_dir = base_data_dir()
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.db = Database(self.data_dir / "datos.sqlite")
        # Si la sesión anterior terminó con «Borrar cookies y caché al salir»,
        # se elimina el perfil persistente antes de abrirlo (almacenamiento
        # local, IndexedDB, cookies persistidas y caché de disco incluidos).
        if self.db.get_setting("borrar_perfil_al_inicio", "0") == "1":
            for subdir in ("perfil", "cache"):
                shutil.rmtree(self.data_dir / subdir, ignore_errors=True)
            self.db.set_setting("borrar_perfil_al_inicio", "0")
        raw_settings = self.db.all_settings()
        self.settings: dict[str, str] = {
            key: raw_settings.get(key, default) for key, default in DEFAULT_SETTINGS.items()
        }
        self._sanitize_settings()
        self.db.sync_apps(APP_CATALOG)

        # ------------------------------ Perfiles --------------------------- #
        self.download_dir = default_download_dir()
        try:
            self.download_dir.mkdir(parents=True, exist_ok=True)
        except OSError:
            pass

        self.persistent_profile = QWebEngineProfile("NavegadorMovil", self)
        self.persistent_profile.setPersistentStoragePath(str(self.data_dir / "perfil"))
        self.persistent_profile.setCachePath(str(self.data_dir / "cache"))
        self.persistent_profile.setHttpCacheType(QWebEngineProfile.HttpCacheType.DiskHttpCache)
        self.persistent_profile.setPersistentCookiesPolicy(
            QWebEngineProfile.PersistentCookiesPolicy.ForcePersistentCookies
        )
        self.persistent_profile.setDownloadPath(str(self.download_dir))
        self.persistent_profile.setHttpAcceptLanguage(ACCEPT_LANGUAGE)
        try:
            self.persistent_profile.setSpellCheckEnabled(False)
        except Exception:
            pass

        # Perfil privado (en memoria, sin registro en disco).
        self.private_profile = QWebEngineProfile(self)
        self.private_profile.setHttpAcceptLanguage(ACCEPT_LANGUAGE)
        try:
            self.private_profile.setSpellCheckEnabled(False)
        except Exception:
            pass

        # Seguridad de red: un interceptor por perfil con la misma configuración.
        self._blocked_session = 0
        self._blocked_by_host: dict[str, int] = {}
        self._last_block_toast = 0.0
        self._last_panel_refresh = 0.0
        self._interceptors: list[SecurityInterceptor] = []
        for profile in (self.persistent_profile, self.private_profile):
            interceptor = SecurityInterceptor(self)
            interceptor.blocked.connect(self._on_request_blocked)
            profile.setUrlRequestInterceptor(interceptor)
            self._interceptors.append(interceptor)
        self._apply_security_settings()

        self._apply_user_agent(reload=False)

        # ----------------------------- Descargas --------------------------- #
        self.download_manager = DownloadManager(
            self.db,
            [self.persistent_profile, self.private_profile],
            download_dir=self.download_dir,
            parent=self,
        )
        self.download_manager.message.connect(self._toast)

        # ------------------------------- UI -------------------------------- #
        self._build_ui()
        self._build_overlays()
        self._setup_shortcuts()

        # Tema inicial (el estilo global se aplica cuando existe QApplication).
        theme.set_active_theme(theme.resolve_theme(self.settings["theme"]))
        app = QGuiApplication.instance()
        if app is not None:
            _ensure_stylesheet(app)
        try:
            QGuiApplication.styleHints().colorSchemeChanged.connect(self._on_system_scheme_changed)
        except Exception:
            pass

        self._timer_session = QTimer(self)
        self._timer_session.setSingleShot(True)
        self._timer_session.setInterval(450)
        self._timer_session.timeout.connect(self._save_session)

        self._init_geometry()
        self._restore_session()

    # ------------------------------------------------------------------ #
    # Configuración
    # ------------------------------------------------------------------ #
    def _sanitize_settings(self) -> None:
        if self.settings["search_engine"] not in SEARCH_ENGINES:
            self.settings["search_engine"] = "google"
        if self.settings["theme"] not in _SETTING_THEMES:
            self.settings["theme"] = "system"
        for key in _BOOL_SETTINGS:
            if self.settings.get(key) not in ("0", "1"):
                self.settings[key] = DEFAULT_SETTINGS[key]
        self.settings["blocklist"] = json.dumps(
            parse_blocklist(self.settings.get("blocklist", "[]")), ensure_ascii=False
        )
        if self.settings["homepage"] != "start":
            parsed = normalize_url_only(self.settings["homepage"])
            self.settings["homepage"] = parsed or "start"

    def _init_geometry(self) -> None:
        screen = QGuiApplication.primaryScreen()
        if screen is not None:
            avail = screen.availableGeometry()
            w = min(412, max(340, avail.width() - 24))
            h = min(892, max(600, avail.height() - 48))
            self.resize(w, h)
            self.setMinimumSize(340, 560)
            frame = self.frameGeometry()
            frame.moveCenter(avail.center())
            self.move(frame.topLeft())
        else:
            self.resize(412, 892)
            self.setMinimumSize(340, 560)

    # ------------------------------------------------------------------ #
    # Construcción de la interfaz
    # ------------------------------------------------------------------ #
    def _build_ui(self) -> None:
        self.root = QWidget()
        self.root.setObjectName("root")
        self.setCentralWidget(self.root)

        root_layout = QVBoxLayout(self.root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # ------------------------- Barra superior -------------------------- #
        self.top_bar = QFrame()
        self.top_bar.setObjectName("topBar")
        self.top_bar.setFixedHeight(60)
        top_layout = QHBoxLayout(self.top_bar)
        top_layout.setContentsMargins(10, 8, 10, 8)
        top_layout.setSpacing(0)

        self.address_pill = QFrame()
        self.address_pill.setObjectName("addressPill")
        self.address_pill.setFixedHeight(44)
        pill_layout = QHBoxLayout(self.address_pill)
        pill_layout.setContentsMargins(8, 0, 5, 0)
        pill_layout.setSpacing(2)

        self.security_icon = QToolButton()
        self.security_icon.setObjectName("pillButton")
        self.security_icon.setFixedSize(28, 28)
        self.security_icon.setIconSize(QSize(16, 16))
        self.security_icon.setCursor(Qt.CursorShape.PointingHandCursor)
        self.security_icon.setToolTip("Seguridad del navegador")
        self.security_icon.clicked.connect(lambda: self.open_panel(self.security_panel))
        icons.apply_icon(self.security_icon, "search", "muted", 16)

        self.address_edit = QLineEdit()
        self.address_edit.setObjectName("addressEdit")
        self.address_edit.setFrame(False)
        self.address_edit.setPlaceholderText("Buscar o escribir dirección")
        self.address_edit.setClearButtonEnabled(False)
        self.address_edit.setMinimumHeight(34)
        self.address_edit.returnPressed.connect(self._submit_address)
        self.address_edit.installEventFilter(self)

        self.star_btn = QToolButton()
        self.star_btn.setObjectName("pillButton")
        self.star_btn.setFixedSize(32, 32)
        self.star_btn.setIconSize(QSize(18, 18))
        self.star_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.star_btn.setToolTip("Añadir a marcadores")
        self.star_btn.clicked.connect(self._toggle_bookmark_active)

        self.reload_btn = QToolButton()
        self.reload_btn.setObjectName("pillButton")
        self.reload_btn.setFixedSize(32, 32)
        self.reload_btn.setIconSize(QSize(18, 18))
        self.reload_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.reload_btn.setToolTip("Recargar")
        icons.apply_icon(self.reload_btn, "reload", "text2", 18)
        self.reload_btn.clicked.connect(self._reload_active)

        pill_layout.addWidget(self.security_icon)
        pill_layout.addWidget(self.address_edit, 1)
        pill_layout.addWidget(self.star_btn)
        pill_layout.addWidget(self.reload_btn)
        top_layout.addWidget(self.address_pill)
        root_layout.addWidget(self.top_bar)

        # ----------------------- Barra de progreso ------------------------- #
        self.progress = QProgressBar()
        self.progress.setObjectName("progress")
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(3)
        root_layout.addWidget(self.progress)

        # --------------------- Contenido (pestañas) ------------------------ #
        self.content_stack = QStackedWidget()
        self.content_stack.setObjectName("contentStack")
        root_layout.addWidget(self.content_stack, 1)

        # ------------------------ Buscar en página ------------------------- #
        self.find_bar = QFrame()
        self.find_bar.setObjectName("findBar")
        self.find_bar.setFixedHeight(48)
        find_layout = QHBoxLayout(self.find_bar)
        find_layout.setContentsMargins(10, 5, 8, 5)
        find_layout.setSpacing(4)
        find_icon = QLabel()
        find_icon.setFixedSize(18, 18)
        find_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icons.apply_icon(find_icon, "search", "muted", 16)
        self.find_edit = QLineEdit()
        self.find_edit.setObjectName("findEdit")
        self.find_edit.setPlaceholderText("Buscar en la página")
        self.find_edit.setClearButtonEnabled(False)
        self.find_edit.setMinimumHeight(32)
        self.find_edit.textChanged.connect(self._on_find_text_changed)
        self.find_edit.installEventFilter(self)
        self.find_count = QLabel("")
        self.find_count.setObjectName("findCount")
        self.find_count.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.find_prev_btn = icon_button(
            "chevron_up", "nav", 18, 34, "findButton", "Coincidencia anterior (Mayús+Intro)"
        )
        self.find_next_btn = icon_button(
            "chevron_down", "nav", 18, 34, "findButton", "Coincidencia siguiente (Intro)"
        )
        self.find_close_btn = icon_button("close", "nav", 18, 34, "findButton", "Cerrar búsqueda (Esc)")
        self.find_prev_btn.clicked.connect(lambda: self._find_step(-1))
        self.find_next_btn.clicked.connect(lambda: self._find_step(1))
        self.find_close_btn.clicked.connect(self._hide_find)
        find_layout.addWidget(find_icon)
        find_layout.addWidget(self.find_edit, 1)
        find_layout.addWidget(self.find_count)
        find_layout.addWidget(self.find_prev_btn)
        find_layout.addWidget(self.find_next_btn)
        find_layout.addWidget(self.find_close_btn)
        self.find_bar.hide()
        root_layout.addWidget(self.find_bar)

        # ------------------------- Barra inferior -------------------------- #
        self.bottom_bar = QFrame()
        self.bottom_bar.setObjectName("bottomBar")
        self.bottom_bar.setFixedHeight(56)
        bottom_layout = QHBoxLayout(self.bottom_bar)
        bottom_layout.setContentsMargins(8, 4, 8, 4)
        bottom_layout.setSpacing(2)

        self.back_btn = icon_button("back", "nav", 22, 44, "navButton", "Atrás")
        self.forward_btn = icon_button("forward", "nav", 22, 44, "navButton", "Adelante")
        self.home_btn = icon_button("home", "nav", 22, 44, "navButton", "Inicio")
        self.back_btn.clicked.connect(self._go_back)
        self.forward_btn.clicked.connect(self._go_forward)
        self.home_btn.clicked.connect(self._on_home_clicked)

        self.tab_counter = QPushButton("1")
        self.tab_counter.setObjectName("tabCounter")
        self.tab_counter.setFixedSize(38, 36)
        self.tab_counter.setCursor(Qt.CursorShape.PointingHandCursor)
        self.tab_counter.setToolTip("Pestañas abiertas")
        self.tab_counter.clicked.connect(self.open_tabs)

        self.menu_btn = icon_button("menu", "nav", 22, 44, "navButton", "Menú")
        self.menu_btn.clicked.connect(self.open_menu)

        bottom_layout.addWidget(self.back_btn)
        bottom_layout.addWidget(self.forward_btn)
        bottom_layout.addWidget(self.home_btn)
        bottom_layout.addStretch(1)
        bottom_layout.addWidget(self.tab_counter)
        bottom_layout.addSpacing(2)
        bottom_layout.addWidget(self.menu_btn)
        root_layout.addWidget(self.bottom_bar)

        self._find_query = ""

    def _build_overlays(self) -> None:
        self.menu_sheet = MenuSheet(self.root)
        self.menu_sheet.newTab.connect(lambda: self.new_tab(focus_address=True))
        self.menu_sheet.newPrivateTab.connect(lambda: self.new_tab(private=True, focus_address=True))
        self.menu_sheet.toggleBookmark.connect(self._toggle_bookmark_active)
        self.menu_sheet.openHistory.connect(lambda: self.open_panel(self.history_panel))
        self.menu_sheet.openBookmarks.connect(lambda: self.open_panel(self.bookmarks_panel))
        self.menu_sheet.openDownloads.connect(lambda: self.open_panel(self.downloads_panel))
        self.menu_sheet.openFind.connect(self.show_find)
        self.menu_sheet.copyLink.connect(self._copy_current_link)
        self.menu_sheet.toggleDesktop.connect(self._set_desktop_sites)
        self.menu_sheet.openSettings.connect(lambda: self.open_panel(self.settings_panel))
        self.menu_sheet.openApps.connect(lambda: self.open_panel(self.apps_panel))
        self.menu_sheet.openSecurity.connect(lambda: self.open_panel(self.security_panel))
        self.menu_sheet.openComments.connect(lambda: self.open_panel(self.comments_panel))

        self.tabs_overlay = TabsOverlay(self.root)
        self.tabs_overlay.tabSelected.connect(self._on_tab_card_selected)
        self.tabs_overlay.tabClosed.connect(self._on_tab_card_closed)
        self.tabs_overlay.newTab.connect(self._on_tabs_overlay_new_tab)
        self.tabs_overlay.newPrivateTab.connect(self._on_tabs_overlay_new_private)
        self.tabs_overlay.closeAll.connect(self._close_all_tabs_requested)
        self.tabs_overlay.dismissed.connect(self._on_tabs_overlay_dismissed)

        self.history_panel = HistoryPanel(self.db, self.root)
        self.bookmarks_panel = BookmarksPanel(self.db, self.root)
        self.downloads_panel = DownloadsPanel(self.download_manager, self.root)
        self.settings_panel = SettingsPanel(self.root)
        self.security_panel = SecurityPanel(self.root)
        self.apps_panel = AppsPanel(self.db, self.root)
        self.comments_panel = CommentsPanel(self.db, self.root)
        self.panels = [
            self.history_panel,
            self.bookmarks_panel,
            self.downloads_panel,
            self.settings_panel,
            self.security_panel,
            self.apps_panel,
            self.comments_panel,
        ]
        for panel in self.panels:
            panel.closed.connect(self._on_panel_closed)
        self.history_panel.openUrl.connect(self._on_panel_open_url)
        self.history_panel.historyChanged.connect(self._on_history_changed)
        self.history_panel.notified.connect(self._toast)
        self.bookmarks_panel.openUrl.connect(self._on_panel_open_url)
        self.bookmarks_panel.bookmarksChanged.connect(self._on_bookmarks_changed)
        self.settings_panel.searchEngineChanged.connect(self._on_setting_engine_changed)
        self.settings_panel.themeChanged.connect(self._on_setting_theme_changed)
        self.settings_panel.desktopChanged.connect(self._set_desktop_sites)
        self.settings_panel.homepageChanged.connect(self._on_setting_homepage_changed)
        self.settings_panel.clearHistoryRequested.connect(self._on_clear_history_requested)
        self.settings_panel.clearCacheRequested.connect(self._on_clear_cache_requested)
        self.settings_panel.securityRequested.connect(
            lambda: self.open_panel(self.security_panel)
        )
        self.settings_panel.appsRequested.connect(lambda: self.open_panel(self.apps_panel))
        self.security_panel.settingChanged.connect(self._on_security_setting_changed)
        self.security_panel.blocklistAddRequested.connect(self._on_blocklist_add)
        self.security_panel.blocklistRemoveRequested.connect(self._on_blocklist_remove)
        self.security_panel.permissionRevoked.connect(self._on_permission_revoked)
        self.security_panel.clearPermissionsRequested.connect(self._on_clear_permissions)
        self.apps_panel.openUrl.connect(self._on_panel_open_url)
        self.apps_panel.appsChanged.connect(self._on_apps_changed)
        self.apps_panel.notified.connect(self._toast)
        self.settings_panel.commentsRequested.connect(lambda: self.open_panel(self.comments_panel))
        self.comments_panel.notified.connect(self._toast)

        self.fs_exit = QPushButton("Salir de pantalla completa")
        self.fs_exit.setObjectName("fsExit")
        self.fs_exit.setCursor(Qt.CursorShape.PointingHandCursor)
        self.fs_exit.setIconSize(QSize(16, 16))
        icons.apply_icon(self.fs_exit, "close", "on_accent", 16, color="#FFFFFF")
        self.fs_exit.clicked.connect(lambda: self._exit_fullscreen(self._fs_tab))
        self.fs_exit.hide()

        self.toast = Toast(self.root)

    def _setup_shortcuts(self) -> None:
        self._shortcuts: list[QShortcut] = []

        def add(sequence, callback) -> None:
            sc = QShortcut(QKeySequence(sequence), self)
            sc.setContext(Qt.ShortcutContext.WindowShortcut)
            sc.activated.connect(callback)
            self._shortcuts.append(sc)

        add("Ctrl+T", lambda: self.new_tab(focus_address=True))
        add("Ctrl+Shift+N", lambda: self.new_tab(private=True, focus_address=True))
        add("Ctrl+W", self._close_active_tab)
        add("Ctrl+Shift+T", self._reopen_closed_tab)
        add("Ctrl+Tab", lambda: self._cycle_tab(1))
        add("Ctrl+Shift+Tab", lambda: self._cycle_tab(-1))
        add("Ctrl+L", self.focus_address_bar)
        add("Ctrl+R", self._reload_active)
        add("F5", self._reload_active)
        add("Ctrl+D", self._toggle_bookmark_active)
        add("Ctrl+H", lambda: self.open_panel(self.history_panel))
        add("Ctrl+J", lambda: self.open_panel(self.downloads_panel))
        add("Ctrl+B", lambda: self.open_panel(self.bookmarks_panel))
        add("Ctrl+F", self.show_find)
        add("Ctrl+,", lambda: self.open_panel(self.settings_panel))
        add("Ctrl+=", self._zoom_in)
        add("Ctrl++", self._zoom_in)
        add("Ctrl+-", self._zoom_out)
        add("Ctrl+0", self._zoom_reset)
        add("Alt+Left", self._go_back)
        add("Alt+Right", self._go_forward)

        # Atajos estándar (incluyen el teclado numérico en algunas plataformas)
        for standard, callback in (
            (QKeySequence.StandardKey.ZoomIn, self._zoom_in),
            (QKeySequence.StandardKey.ZoomOut, self._zoom_out),
        ):
            sc = QShortcut(QKeySequence(standard), self)
            sc.setContext(Qt.ShortcutContext.WindowShortcut)
            sc.activated.connect(callback)
            self._shortcuts.append(sc)

    # ------------------------------------------------------------------ #
    # Sesión
    # ------------------------------------------------------------------ #
    def _restore_session(self) -> None:
        raw = self.db.get_setting("session_tabs")
        session = load_session(raw)
        self._restoring = True
        try:
            if session:
                for item in session[:MAX_RESTORED_TABS]:
                    if item is None:
                        self.new_tab(activate=False, homepage_default=False)
                    else:
                        self.new_tab(url=item, activate=False, homepage_default=False)
                try:
                    index = int(self.db.get_setting("session_active", "0") or 0)
                except (TypeError, ValueError):
                    index = 0
                index = max(0, min(index, len(self.tabs) - 1))
                self._activate_tab(self.tabs[index], ensure_loaded=True)
            else:
                self.new_tab(activate=True)
        finally:
            self._restoring = False
        self._update_ui()

    def _session_url(self, tab: Tab) -> str | None:
        if tab.pending_url:
            return tab.pending_url if is_web_url(tab.pending_url) else None
        if tab.view is None:
            return None
        url = tab.url
        if not url or _is_blank_url(url):
            return None
        return url if is_web_url(url) else None

    def _session_snapshot(self) -> tuple[list[str | None], int]:
        """Devuelve (pestañas no privadas, índice activo).

        Las pestañas privadas nunca se guardan en disco; si la activa es privada,
        se restaura como activa la primera pestaña normal.
        """
        items: list[str | None] = []
        active = 0
        for tab in self.tabs:
            if tab.private:
                continue
            if tab is self.active_tab:
                active = len(items)
            items.append(self._session_url(tab))
        if not items:
            active = 0
        return items, active

    def _save_session(self) -> None:
        if self._closing or self._db_closed:
            return
        items, active = self._session_snapshot()
        try:
            payload = json.dumps(items, ensure_ascii=False)
        except (TypeError, ValueError):
            return
        try:
            self.db.set_setting("session_tabs", payload)
            self.db.set_setting("session_active", str(active))
        except sqlite3.Error:
            pass

    def _schedule_session_save(self) -> None:
        if self._closing or self._restoring or self._db_closed:
            return
        if self._timer_session.isActive():
            self._timer_session.stop()
        self._timer_session.start()

    # ------------------------------------------------------------------ #
    # Utilidades de pestañas
    # ------------------------------------------------------------------ #
    def _valid_tab(self, tab: Tab | None) -> bool:
        return tab is not None and not self._closing and not tab.closed and tab in self.tabs

    def _clean_target(self, url: str | None) -> str | None:
        if not url:
            return None
        text = url.strip()
        if text == "about:blank":
            return "about:blank"
        if is_web_url(text):
            return text
        return normalize_url_only(text)

    def _on_start_search(self, tab: Tab, text: str) -> None:
        if not self._valid_tab(tab):
            return
        url = normalize_input(text, self.settings.get("search_engine", "google"))
        if not url:
            return
        if tab is not self.active_tab:
            self._activate_tab(tab)
        self._navigate_tab(tab, url)

    def _on_start_open(self, tab: Tab, url: str) -> None:
        if not self._valid_tab(tab):
            return
        target = self._clean_target(url)
        if not target or target == "about:blank":
            return
        if tab is not self.active_tab:
            self._activate_tab(tab)
        self._navigate_tab(tab, target)

    def _on_start_history(self, tab: Tab) -> None:
        if not self._valid_tab(tab):
            return
        if tab is not self.active_tab:
            self._activate_tab(tab)
        self.open_panel(self.history_panel)

    def _on_start_apps(self, tab: Tab) -> None:
        if not self._valid_tab(tab):
            return
        if tab is not self.active_tab:
            self._activate_tab(tab)
        self.open_panel(self.apps_panel)

    def _on_start_panel(self, tab: Tab, panel) -> None:
        """Abre un panel de la app desde los accesos rápidos de la portada."""
        if not self._valid_tab(tab) or panel is None:
            return
        if tab is not self.active_tab:
            self._activate_tab(tab)
        self.open_panel(panel)

    def _ensure_start_page(self, tab: Tab) -> StartPage:
        if tab.start_page is not None:
            return tab.start_page
        page = StartPage(self.db, tab.container)
        page.refresh(tab.private)
        page.searchRequested.connect(lambda text, t=tab: self._on_start_search(t, text))
        page.openUrl.connect(lambda url, t=tab: self._on_start_open(t, url))
        page.showHistoryRequested.connect(lambda t=tab: self._on_start_history(t))
        page.showAppsRequested.connect(lambda t=tab: self._on_start_apps(t))
        page.showBookmarksRequested.connect(lambda t=tab: self._on_start_panel(t, self.bookmarks_panel))
        page.showDownloadsRequested.connect(lambda t=tab: self._on_start_panel(t, self.downloads_panel))
        page.showSecurityRequested.connect(lambda t=tab: self._on_start_panel(t, self.security_panel))
        page.showCommentsRequested.connect(lambda t=tab: self._on_start_panel(t, self.comments_panel))
        tab.start_page = page
        tab.stack.addWidget(page)
        return page

    def _ensure_error_page(self, tab: Tab) -> ErrorPage:
        if tab.error_page is not None:
            return tab.error_page
        page = ErrorPage(tab.container)
        page.retryRequested.connect(lambda t=tab: self._retry_tab(t))
        page.homeRequested.connect(lambda t=tab: self._go_home_tab(t))
        tab.error_page = page
        tab.stack.addWidget(page)
        return page

    def _ensure_view(self, tab: Tab) -> QWebEngineView | None:
        if tab.view is not None:
            return tab.view
        if not self._valid_tab(tab):
            return None
        profile = self.private_profile if tab.private else self.persistent_profile
        view = QWebEngineView()
        view.setObjectName("webView")
        page = MobileWebPage(profile, view, self)
        view.setPage(page)

        try:
            settings: QWebEngineSettings = page.settings()
            WA = QWebEngineSettings.WebAttribute
            settings.setAttribute(WA.JavascriptCanOpenWindows, True)
            settings.setAttribute(WA.FullScreenSupportEnabled, True)
            settings.setAttribute(WA.PdfViewerEnabled, True)
            settings.setAttribute(WA.LocalContentCanAccessFileUrls, True)
            settings.setAttribute(WA.FocusOnNavigationEnabled, True)
        except Exception:
            pass

        background = QColor(theme.colors()["bg"])
        try:
            page.setBackgroundColor(background)
        except Exception:
            pass

        view.setZoomFactor(tab.zoom)
        view.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        view.customContextMenuRequested.connect(lambda pos, t=tab: self._on_view_context_menu(t, pos))
        view.titleChanged.connect(lambda title, t=tab: self._on_title_changed(t, title))
        view.urlChanged.connect(lambda url, t=tab: self._on_url_changed(t, url))
        view.loadStarted.connect(lambda t=tab: self._on_load_started(t))
        view.loadProgress.connect(lambda value, t=tab: self._on_load_progress(t, value))
        view.loadFinished.connect(lambda ok, t=tab: self._on_load_finished(t, ok))
        view.renderProcessTerminated.connect(
            lambda status, code, t=tab: self._on_render_terminated(t, status, code)
        )
        page.loadingChanged.connect(lambda info, t=tab: self._on_loading_changed(t, info))
        page.certificateError.connect(self._on_certificate_error)
        page.permissionRequested.connect(self._on_permission_requested)
        page.fullScreenRequested.connect(
            lambda request, t=tab: self._on_fullscreen_requested(t, request)
        )
        page.findTextFinished.connect(lambda result, t=tab: self._on_find_finished(t, result))

        tab.view = view
        tab.page = page
        tab.stack.addWidget(view)
        return view

    def new_tab(
        self,
        url: str | None = None,
        *,
        private: bool = False,
        activate: bool = True,
        homepage_default: bool = True,
        focus_address: bool = False,
    ) -> Tab:
        """Crea una pestaña nueva. Sin URL usa la página de inicio configurada."""
        tab = Tab(self._next_tab_id, private)
        self._next_tab_id += 1
        self.content_stack.addWidget(tab.container)
        self.tabs.append(tab)

        if url is None and homepage_default:
            url = homepage_url(self.settings.get("homepage", "start"))
        target = self._clean_target(url) if url is not None else None
        if not target or target == "about:blank":
            page = self._ensure_start_page(tab)
            tab.stack.setCurrentWidget(page)
        else:
            tab.pending_url = target
            tab.url = target
            tab.title = host_of(target) or pretty_url(target) or "Nueva pestaña"

        self.tab_counter.setText(str(max(1, len(self.tabs))))
        if activate:
            self._activate_tab(tab, ensure_loaded=True)
            if focus_address:
                self.focus_address_bar(select=True)
        self._schedule_session_save()
        return tab

    def _add_popup_tab(self, opener: Tab | None) -> Tab:
        private = bool(opener.private) if opener is not None else False
        tab = Tab(self._next_tab_id, private)
        self._next_tab_id += 1
        tab.is_popup = True
        tab.title = "Nueva pestaña"
        self.content_stack.addWidget(tab.container)
        self.tabs.append(tab)
        self.tab_counter.setText(str(max(1, len(self.tabs))))
        self._activate_tab(tab, ensure_loaded=False)
        view = self._ensure_view(tab)
        if view is not None:
            tab.stack.setCurrentWidget(view)
            tab.url = "about:blank"
        if tab is self.active_tab:
            self._update_ui()
        self._schedule_session_save()
        return tab

    def create_popup_page(self, opener_page: QWebEnginePage, window_type) -> QWebEnginePage | None:
        """Llamado desde MobileWebPage.createWindow: abre una pestaña nueva."""
        opener: Tab | None = None
        for tab in self.tabs:
            if tab.page is opener_page:
                opener = tab
                break
        if opener is None:
            opener = self.active_tab
        tab = self._add_popup_tab(opener)
        return tab.page

    # ------------------------------------------------------------------ #
    # Activación y cierre de pestañas
    # ------------------------------------------------------------------ #
    def _activate_tab(self, tab: Tab, ensure_loaded: bool = True) -> None:
        if not self._valid_tab(tab):
            return
        if self._fs_tab is not None and self._fs_tab is not tab:
            self._exit_fullscreen(self._fs_tab)
        if self.find_bar.isVisible():
            self._hide_find()
        if self.address_edit.hasFocus():
            self.address_edit.clearFocus()
        self.active_tab = tab
        self.content_stack.setCurrentWidget(tab.container)
        pending = tab.pending_url
        if ensure_loaded and pending is not None:
            tab.pending_url = None
            self._navigate_tab(tab, pending)
        self._update_ui()
        self._schedule_session_save()

    def _cycle_tab(self, delta: int) -> None:
        if len(self.tabs) < 2 or self.active_tab not in self.tabs:
            return
        if self.tabs_overlay.isVisible():
            self.tabs_overlay.dismiss()
        index = (self.tabs.index(self.active_tab) + delta) % len(self.tabs)
        self._activate_tab(self.tabs[index])

    def _close_active_tab(self) -> None:
        if self.active_tab is not None:
            self.close_tab(self.active_tab)

    def close_tab(
        self,
        tab: Tab | None,
        *,
        create_replacement: bool = True,
        record_closed: bool = True,
    ) -> None:
        if tab is None or tab.closed or tab not in self.tabs:
            return
        if self._fs_tab is tab:
            self._exit_fullscreen(tab)

        was_active = tab is self.active_tab
        was_private = tab.private
        if record_closed:
            self._closed_stack.append(self._session_url(tab))
            del self._closed_stack[:-10]

        if self.address_edit.hasFocus():
            self.address_edit.clearFocus()
        if self.find_bar.isVisible():
            self._hide_find()

        index = self.tabs.index(tab)
        tab.closed = True
        self.tabs.remove(tab)
        if was_active:
            self.active_tab = None
        self.content_stack.removeWidget(tab.container)
        tab.container.hide()
        tab.container.setParent(None)
        tab.container.deleteLater()
        tab.view = None
        tab.page = None
        tab.start_page = None
        tab.error_page = None

        if not self.tabs:
            if create_replacement:
                self.new_tab(activate=True)
        elif was_active:
            neighbour = self.tabs[min(index, len(self.tabs) - 1)]
            self._activate_tab(neighbour)

        if was_private and not any(t.private for t in self.tabs):
            self._clear_private_data()

        self.tab_counter.setText(str(max(1, len(self.tabs))))
        if self.active_tab is not None and not self._closing:
            self._update_ui()
        self._schedule_session_save()

    def _reopen_closed_tab(self) -> None:
        if not self._closed_stack:
            self._toast("No hay pestañas cerradas para reabrir")
            return
        url = self._closed_stack.pop()
        self.new_tab(url=url, activate=True, homepage_default=False)

    def _close_all_tabs_requested(self) -> None:
        count = len(self.tabs)
        ok = confirm(
            self,
            "Cerrar todas las pestañas",
            f"¿Seguro que quieres cerrar las {count} pestañas abiertas?",
            "Cerrar todas",
            danger=True,
        )
        if not ok:
            return
        if self.tabs_overlay.isVisible():
            self.tabs_overlay.dismiss()
        self._close_all_tabs()

    def _close_all_tabs(self) -> None:
        had_private = any(t.private for t in self.tabs)
        if self.find_bar.isVisible():
            self._hide_find()
        if self.address_edit.hasFocus():
            self.address_edit.clearFocus()
        self.active_tab = None
        for tab in list(self.tabs):
            self.close_tab(tab, create_replacement=False, record_closed=False)
        self._closed_stack.clear()
        if had_private:
            self._clear_private_data()
        self.new_tab(activate=True)

    # ------------------------------------------------------------------ #
    # Navegación
    # ------------------------------------------------------------------ #
    def _navigate_tab(self, tab: Tab, url: str) -> None:
        if not self._valid_tab(tab):
            return
        if not url:
            return
        if url == "about:blank":
            self._go_home_tab(tab)
            return
        view = self._ensure_view(tab)
        if view is None:
            return
        tab.load_error = None
        tab.error_url = None
        tab.pending_url = None
        tab.navigating_home_start = False
        tab.url = url
        if not tab.title or tab.title == "Nueva pestaña":
            tab.title = host_of(url) or pretty_url(url) or "Nueva pestaña"
        tab.stack.setCurrentWidget(view)
        view.load(QUrl(url))
        if tab is self.active_tab:
            self._update_ui()
        self._schedule_session_save()

    def _go_home_tab(self, tab: Tab) -> None:
        if not self._valid_tab(tab):
            return
        if tab is not self.active_tab:
            self._activate_tab(tab)
        home = homepage_url(self.settings.get("homepage", "start"))
        if home:
            self._navigate_tab(tab, home)
            return
        view = tab.view
        if view is None:
            self._show_start_ui(tab, refresh=True)
            return
        current = view.url().toString()
        if _is_blank_url(current) or tab.showing_start:
            self._show_start_ui(tab, refresh=True)
            return
        # Cargar about:blank añade una entrada al historial, como un inicio real.
        tab.is_popup = False
        tab.navigating_home_start = True
        tab.load_error = None
        tab.error_url = None
        tab.pending_url = None
        tab.url = ""
        tab.title = ""
        tab.stack.setCurrentWidget(view)
        view.load(QUrl("about:blank"))
        if tab is self.active_tab:
            self._update_ui()

    def _on_home_clicked(self) -> None:
        if self.active_tab is not None:
            self._go_home_tab(self.active_tab)

    def _go_back(self) -> None:
        tab = self.active_tab
        if tab is None or tab.view is None:
            return
        if tab.view.history().canGoBack():
            tab.view.history().back()

    def _go_forward(self) -> None:
        tab = self.active_tab
        if tab is None or tab.view is None:
            return
        if tab.view.history().canGoForward():
            tab.view.history().forward()

    def _show_start_ui(self, tab: Tab, refresh: bool = True) -> None:
        if not self._valid_tab(tab):
            return
        page = self._ensure_start_page(tab)
        if refresh:
            page.refresh(tab.private)
        tab.stack.setCurrentWidget(page)
        tab.is_popup = False
        tab.url = ""
        tab.title = ""
        tab.loading = False
        tab.progress_value = 0
        tab.visit_id = None
        tab.load_error = None
        tab.error_url = None
        tab.navigating_home_start = False
        if tab is self.active_tab:
            self._update_ui()
        self._schedule_session_save()

    # ------------------------------------------------------------------ #
    # Señales de la vista web
    # ------------------------------------------------------------------ #
    def _on_title_changed(self, tab: Tab, title: str) -> None:
        if not self._valid_tab(tab):
            return
        clean = " ".join((title or "").split())
        if not clean:
            return
        if tab.showing_start or tab.navigating_home_start:
            return
        if clean == "about:blank":
            return
        tab.title = clean
        if tab.visit_id is not None and tab.url == tab.last_recorded_url and not tab.private:
            self.db.update_visit_title(tab.visit_id, clean)
        if is_recordable_url(tab.url) and self.db.is_bookmarked(tab.url):
            self.db.update_bookmark_title(tab.url, clean)
        if tab is self.active_tab:
            self._update_window_title()

    def _on_url_changed(self, tab: Tab, url: QUrl) -> None:
        if not self._valid_tab(tab) or tab.view is None:
            return
        text = url.toString()
        scheme = url.scheme().lower()
        if scheme == "chrome-error" or text.startswith("chrome-error:"):
            return
        if _is_blank_url(text):
            if tab.is_popup:
                if not tab.loading:
                    tab.url = "about:blank"
                    if tab is self.active_tab:
                        self._update_ui()
                return
            if tab.loading or tab.navigating_home_start:
                return  # se decidirá al terminar la carga
            self._show_start_ui(tab, refresh=True)
            return

        tab.url = text
        if not tab.loading:
            # Cambio de URL sin recarga (history.pushState, anclas…)
            tab.stack.setCurrentWidget(tab.view)
            self._record_visit(tab)
        if tab is self.active_tab:
            self._update_address_display()
            self._update_security_icon()
            self._update_star()
            self._update_nav_buttons()
            self._update_window_title()
        self._schedule_session_save()

    def _on_load_started(self, tab: Tab) -> None:
        if not self._valid_tab(tab):
            return
        tab.loading = True
        tab.progress_value = 0
        tab.load_error = None
        tab.error_url = None
        tab.visit_id = None
        view = tab.view
        if view is None:
            return
        if tab.navigating_home_start:
            tab.url = ""
        tab.stack.setCurrentWidget(view)
        if tab is self.active_tab:
            self.progress.setValue(0)
            self._refresh_reload_icon(tab)
            self._update_nav_buttons()
            self._update_address_display()
            self._update_security_icon()
            self._update_star()

    def _on_load_progress(self, tab: Tab, value: int) -> None:
        if not self._valid_tab(tab):
            return
        tab.progress_value = max(0, min(100, int(value)))
        if tab is self.active_tab and tab.loading:
            self.progress.setValue(tab.progress_value)

    def _on_load_finished(self, tab: Tab, ok: bool) -> None:
        if not self._valid_tab(tab) or tab.view is None:
            return
        tab.loading = False
        if tab is self.active_tab:
            self.progress.setValue(0)
            self._refresh_reload_icon(tab)
            self._update_nav_buttons()

        if ok:
            url = tab.view.url().toString()
            tab.navigating_home_start = False
            if _is_blank_url(url) and not tab.is_popup:
                self._show_start_ui(tab, refresh=True)
                return
            if _is_blank_url(url):
                tab.url = "about:blank"
            else:
                tab.url = url
            tab.stack.setCurrentWidget(tab.view)
            self._record_visit(tab)
            if tab is self.active_tab:
                self._update_ui()
            else:
                self._schedule_session_save()
        else:
            # Dejar que loadingChanged entregue el error antes de decidir.
            QTimer.singleShot(0, lambda t=tab: self._finalize_failed_load(t))

    def _on_loading_changed(self, tab: Tab, info: QWebEngineLoadingInfo) -> None:
        if not self._valid_tab(tab):
            return
        try:
            if info.status() != QWebEngineLoadingInfo.LoadStatus.LoadFailedStatus:
                return
            if info.isDownload():
                return  # una descarga no es un error de navegación
            code = int(info.errorCode())
            if code == -3:  # ERR_ABORTED: carga detenida por el usuario
                return
            domain = info.errorDomain()
            title, text = self._describe_load_error(domain, code)
            url = info.url().toString()
            if not url or _is_blank_url(url):
                url = tab.url
            tab.load_error = {
                "url": url,
                "title": title,
                "message": text,
                "detail": info.errorString() or "",
            }
        except RuntimeError:
            pass

    @staticmethod
    def _describe_load_error(domain, code: int) -> tuple[str, str]:
        """Traduce el error de red de Chromium a un título y un consejo en español."""
        ED = QWebEngineLoadingInfo.ErrorDomain
        if domain == ED.DnsErrorDomain or code == -105:  # ERR_NAME_NOT_RESOLVED
            return (
                "No se encontró el servidor",
                "Comprueba que la dirección esté bien escrita y que tengas conexión a Internet.",
            )
        if code == -106:  # ERR_INTERNET_DISCONNECTED
            return (
                "Sin conexión a Internet",
                "Comprueba tu conexión de red (Wi-Fi o datos móviles) e inténtalo de nuevo.",
            )
        if domain == ED.CertificateErrorDomain:
            return (
                "Conexión no segura",
                "El certificado de seguridad de este sitio no es válido, por lo que no se ha cargado la página.",
            )
        if code in (-7, -118):  # ERR_TIMED_OUT, ERR_CONNECTION_TIMED_OUT
            return (
                "El sitio tardó demasiado en responder",
                "El servidor no respondió a tiempo. Comprueba tu conexión e inténtalo de nuevo.",
            )
        if code == -102:  # ERR_CONNECTION_REFUSED
            return (
                "El sitio rechazó la conexión",
                "El servidor no acepta conexiones en este momento. Inténtalo de nuevo más tarde.",
            )
        if code == -20:  # ERR_BLOCKED_BY_CLIENT
            return (
                "No se pudo cargar la página",
                "Una extensión o política de seguridad del navegador ha bloqueado esta solicitud.",
            )
        if domain == ED.ConnectionErrorDomain or code in (-100, -101, -104, -109):
            return (
                "No se puede conectar con el sitio",
                "El sitio no está disponible o rechazó la conexión. Comprueba tu conexión a Internet e inténtalo de nuevo.",
            )
        return (
            "No se pudo cargar la página",
            "Se produjo un error al cargar la página. Comprueba tu conexión e inténtalo de nuevo.",
        )

    def _finalize_failed_load(self, tab: Tab) -> None:
        if not self._valid_tab(tab) or tab.view is None:
            return
        if tab.loading:
            return  # ya empezó otra carga
        error = tab.load_error
        tab.load_error = None
        if not error:
            return
        self._show_error_ui(tab, error)

    def _show_error_ui(self, tab: Tab, error: dict) -> None:
        page = self._ensure_error_page(tab)
        url = error.get("url") or tab.url
        if url and not _is_blank_url(url):
            tab.url = url
        tab.error_url = tab.url or None
        title = error.get("title") or "No se pudo cargar la página"
        tab.title = title
        tab.navigating_home_start = False
        page.title_label.setText(title)
        page.message_label.setText(error.get("message") or "")
        host_text = pretty_url(tab.url) if tab.url else ""
        detail = (error.get("detail") or "").strip()
        if detail:
            host_text = f"{host_text}\n{detail}" if host_text else detail
        page.host_label.setText(host_text)
        page.host_label.setVisible(bool(host_text))
        tab.stack.setCurrentWidget(page)
        if tab is self.active_tab:
            self._update_ui()
        self._schedule_session_save()

    def _retry_tab(self, tab: Tab) -> None:
        if not self._valid_tab(tab):
            return
        url = tab.error_url or tab.url
        if not url:
            self._go_home_tab(tab)
            return
        if tab is not self.active_tab:
            self._activate_tab(tab)
        self._navigate_tab(tab, url)

    def _on_render_terminated(self, tab: Tab, status, code: int) -> None:
        if not self._valid_tab(tab) or tab.view is None:
            return
        tab.loading = False
        url = tab.url or tab.view.url().toString()
        self._show_error_ui(
            tab,
            {
                "url": url,
                "title": "La página dejó de responder",
                "message": "El proceso que muestra esta página se ha detenido. Puedes intentar recargarla.",
                "detail": f"Código de error: {code}",
            },
        )

    def _record_visit(self, tab: Tab) -> None:
        if tab.private or self._closing or self._db_closed:
            return
        url = tab.url
        if not is_recordable_url(url):
            return
        if url == tab.last_recorded_url:
            return
        title = tab.title if tab.title not in ("", "Nueva pestaña") else ""
        if not title:
            title = host_of(url)
        try:
            visit_id = self.db.add_visit(url, title, int(time.time()))
        except sqlite3.Error:
            return
        tab.visit_id = visit_id
        tab.last_recorded_url = url

    # ------------------------------------------------------------------ #
    # Certificados, permisos y pantalla completa
    # ------------------------------------------------------------------ #
    def _on_certificate_error(self, error) -> None:
        try:
            overridable = bool(error.isOverridable())
            host = error.url().host() or host_of(error.url().toString()) or "este sitio"
            description = error.description() or ""
        except Exception:
            overridable, host, description = False, "este sitio", ""
        if not overridable:
            try:
                error.rejectCertificate()
            except RuntimeError:
                pass
            self._toast(f"No se pudo conectar de forma segura con {host}", danger=True)
            return
        try:
            error.defer()
        except RuntimeError:
            pass
        accepted = confirm(
            self,
            "Conexión no segura",
            f"El certificado de seguridad de {host} no es válido:\n{description}\n\n"
            "¿Quieres continuar de todos modos? No es recomendable introducir datos personales en este sitio.",
            "Continuar",
            "Volver atrás",
            danger=True,
        )
        try:
            if accepted:
                error.acceptCertificate()
            else:
                error.rejectCertificate()
        except RuntimeError:
            pass

    def _on_permission_requested(self, permission: QWebEnginePermission) -> None:
        try:
            if not permission.isValid():
                return
            ptype = permission.permissionType()
            qorigin = permission.origin()
            scheme = qorigin.scheme().lower()
            host = (qorigin.host() or "").lower()
            port = qorigin.port()
            if host:
                origin = f"{scheme}://{host}"
                if port != -1 and not (
                    (scheme == "https" and port == 443) or (scheme == "http" and port == 80)
                ):
                    origin += f":{port}"
            else:
                origin = qorigin.toString()
        except RuntimeError:
            return
        type_name = getattr(ptype, "name", str(ptype))
        action = _PERMISSION_TEXT.get(type_name)
        if action is None:
            self._deny_permission(permission)
            return

        # Los permisos recordados se aplican a todos los sitios; en una pestaña
        # privada nunca se guardan decisiones nuevas.
        private = bool(self.active_tab is not None and self.active_tab.private)
        decision = None if private else self.db.get_site_permission(origin, type_name)
        if decision == "allow":
            self._grant_permission(permission)
            return
        if decision == "deny":
            self._deny_permission(permission)
            return

        site = host or origin or "Este sitio"
        choice = permission_choice(
            self,
            "Permiso del sitio",
            f"{site} quiere {action}.\n\n¿Quieres permitirlo?",
        )
        if choice == "once":
            self._grant_permission(permission)
            return
        if choice == "always":
            if not private:
                self.db.set_site_permission(origin, type_name, "allow")
                self._refresh_security_panel()
                self._update_security_icon()
                self._toast(f"Permiso recordado para {site}: permitido")
            self._grant_permission(permission)
            return
        if not private:
            self.db.set_site_permission(origin, type_name, "deny")
            self._refresh_security_panel()
            self._update_security_icon()
            self._toast(f"Permiso recordado para {site}: bloqueado")
        self._deny_permission(permission)

    @staticmethod
    def _grant_permission(permission: QWebEnginePermission) -> None:
        try:
            permission.grant()
        except Exception:
            pass

    @staticmethod
    def _deny_permission(permission: QWebEnginePermission) -> None:
        try:
            permission.deny()
        except Exception:
            pass

    def _on_fullscreen_requested(self, tab: Tab, request) -> None:
        if not self._valid_tab(tab):
            try:
                request.reject()
            except RuntimeError:
                pass
            return
        try:
            entering = bool(request.toggleOn())
        except Exception:
            entering = True
        try:
            request.accept()
        except RuntimeError:
            return
        if entering:
            if tab is not self.active_tab:
                self._activate_tab(tab)
            self._enter_fullscreen(tab)
        else:
            self._restore_chrome()

    def _enter_fullscreen(self, tab: Tab) -> None:
        self._dismiss_transient()
        if self.find_bar.isVisible():
            self._hide_find()
        self._fs_tab = tab
        self.top_bar.hide()
        self.progress.hide()
        self.find_bar.hide()
        self.bottom_bar.hide()
        self.fs_exit.show()
        self.fs_exit.adjustSize()
        self._position_fs_exit()
        self.fs_exit.raise_()
        self.fs_exit.setFocus(Qt.FocusReason.OtherFocusReason)

    def _restore_chrome(self) -> None:
        if self._fs_tab is None and self.top_bar.isVisible():
            return
        self._fs_tab = None
        self.fs_exit.hide()
        self.top_bar.show()
        self.progress.show()
        self.bottom_bar.show()
        self._update_ui()

    def _exit_fullscreen(self, tab: Tab | None = None) -> None:
        target = tab or self._fs_tab or self.active_tab
        if target is not None and target.page is not None:
            try:
                target.page.triggerAction(QWebEnginePage.WebAction.ExitFullScreen)
            except RuntimeError:
                pass
        self._restore_chrome()

    def _position_fs_exit(self) -> None:
        rect = self.root.rect()
        self.fs_exit.move(max(8, rect.width() - self.fs_exit.width() - 12), 12)

    # ------------------------------------------------------------------ #
    # Actualización de la interfaz
    # ------------------------------------------------------------------ #
    def _display_text(self, tab: Tab | None) -> str:
        if tab is None:
            return ""
        if tab.showing_start or tab.view is None:
            return ""
        url = tab.url
        if not url or _is_blank_url(url):
            return ""
        return pretty_url(url)

    def _update_address_display(self, force: bool = False) -> None:
        if self.address_edit.hasFocus() and not force:
            return
        text = self._display_text(self.active_tab)
        if self.address_edit.text() != text:
            self.address_edit.setText(text)
            self.address_edit.setCursorPosition(0)

    def _blocked_text(self) -> str:
        count = self._blocked_session
        if count <= 0:
            return ""
        if count == 1:
            return " · 1 solicitud bloqueada"
        return f" · {count} solicitudes bloqueadas"

    def _update_security_icon(self) -> None:
        tab = self.active_tab
        extra = self._blocked_text()
        if tab is None or tab.view is None or tab.showing_start:
            icons.apply_icon(self.security_icon, "search", "muted", 16)
            self.security_icon.setToolTip("Seguridad del navegador" + extra)
            return
        url = tab.url or ""
        if url.startswith("https://"):
            icons.apply_icon(self.security_icon, "lock", "success", 15)
            self.security_icon.setToolTip("Conexión segura (HTTPS)" + extra)
        elif url.startswith("http://"):
            icons.apply_icon(self.security_icon, "globe", "muted", 16)
            host = host_of(url)
            if self.settings.get("https_only", "1") == "1" and not is_local_host(host):
                tip = "Conexión no cifrada (HTTP); HTTPS obligatorio la convertirá en HTTPS al recargar"
            else:
                tip = "Conexión no cifrada (HTTP)"
            self.security_icon.setToolTip(tip + extra)
        else:
            icons.apply_icon(self.security_icon, "globe", "muted", 16)
            self.security_icon.setToolTip("Seguridad del navegador" + extra)

    def _can_bookmark_active(self) -> bool:
        tab = self.active_tab
        if not self._valid_tab(tab) or tab is None:
            return False
        if tab.view is None or tab.loading or tab.error_url is not None:
            return False
        if tab.stack.currentWidget() is not tab.view:
            return False
        try:
            view_url = tab.view.url().toString()
        except RuntimeError:
            return False
        return is_recordable_url(tab.url) and tab.url == view_url

    def _update_star(self) -> None:
        tab = self.active_tab
        can = self._can_bookmark_active() and tab is not None
        bookmarked = False
        if can and tab is not None:
            try:
                bookmarked = self.db.is_bookmarked(tab.url)
            except sqlite3.Error:
                bookmarked = False
        self.star_btn.setEnabled(bool(can))
        if bookmarked:
            role = "amber"
            name = "star_fill"
            tip = "Quitar de marcadores"
        else:
            role = "muted"
            name = "star"
            tip = "Añadir a marcadores"
        icons.apply_icon(self.star_btn, name, role, 18)
        self.star_btn.setToolTip(tip)

    def _update_nav_buttons(self) -> None:
        tab = self.active_tab
        view = tab.view if tab is not None else None
        can_back = False
        can_forward = False
        if view is not None:
            try:
                history = view.history()
                can_back = bool(history.canGoBack())
                can_forward = bool(history.canGoForward())
            except RuntimeError:
                pass
        self.back_btn.setEnabled(can_back)
        self.forward_btn.setEnabled(can_forward)
        self.home_btn.setEnabled(tab is not None)
        # La pestaña activa está en la portada: resalta el botón Inicio.
        at_home = bool(tab is not None and tab.showing_start)
        set_prop(self.home_btn, "active", "true" if at_home else "false")
        icons.refresh_icons(self.bottom_bar)

    def _refresh_reload_icon(self, tab: Tab | None) -> None:
        view = tab.view if tab is not None else None
        if tab is None:
            self.reload_btn.setEnabled(False)
            icons.apply_icon(self.reload_btn, "reload", "text2", 18)
            self.reload_btn.setToolTip("Recargar")
            return
        enabled = view is not None and tab.stack.currentWidget() is not tab.start_page
        if tab.loading:
            name = "close"
            tip = "Detener carga"
        else:
            name = "reload"
            tip = "Recargar"
        self.reload_btn.setEnabled(enabled)
        icons.apply_icon(self.reload_btn, name, "text2", 18)
        self.reload_btn.setToolTip(tip)

    def _update_window_title(self) -> None:
        tab = self.active_tab
        if tab is not None and tab.title and not tab.showing_start:
            self.setWindowTitle(f"{tab.title} — {APP_NAME}")
        else:
            self.setWindowTitle(APP_NAME)

    def _update_ui(self) -> None:
        tab = self.active_tab
        private = bool(tab is not None and tab.private)
        for bar in (self.top_bar, self.bottom_bar):
            if bool(bar.property("private")) != private:
                bar.setProperty("private", private)
                repolish_tree(bar)
        icons.refresh_icons(self.top_bar)
        icons.refresh_icons(self.bottom_bar)
        self.tab_counter.setText(str(max(1, len(self.tabs))))
        self._update_address_display()
        self._update_security_icon()
        self._update_star()
        self._update_nav_buttons()
        self._refresh_reload_icon(tab)
        if tab is not None and tab.loading:
            self.progress.setValue(tab.progress_value)
        else:
            self.progress.setValue(0)
        self._update_window_title()

    # ------------------------------------------------------------------ #
    # Barra de direcciones
    # ------------------------------------------------------------------ #
    def focus_address_bar(self, select: bool = True) -> None:
        if self._closing:
            return
        self._dismiss_transient()
        for panel in self.panels:
            if panel.isVisible():
                panel.close_now()
        if self.tabs_overlay.isVisible():
            self.tabs_overlay.dismiss()
        if self._fs_tab is not None:
            self._exit_fullscreen(self._fs_tab)
        self.address_edit.setFocus(Qt.FocusReason.ShortcutFocusReason)
        if select:
            self.address_edit.selectAll()

    def _submit_address(self) -> None:
        text = self.address_edit.text().strip()
        tab = self.active_tab
        if not text:
            return
        if text.lower() in ("inicio", "home", "start") and tab is not None:
            self.address_edit.clearFocus()
            self._go_home_tab(tab)
            return
        url = normalize_input(text, self.settings.get("search_engine", "google"))
        self.address_edit.clearFocus()
        if not url:
            self._update_address_display(force=True)
            return
        if tab is None:
            tab = self.new_tab(url=url, activate=True, homepage_default=False)
        else:
            self._navigate_tab(tab, url)
        self._update_address_display(force=True)
        self.setFocus(Qt.FocusReason.OtherFocusReason)

    def eventFilter(self, watched, event) -> bool:  # noqa: N802
        etype = event.type()
        if watched is self.address_edit:
            if etype == QEvent.Type.FocusIn:
                set_prop(self.address_pill, "focused", "true")
                QTimer.singleShot(0, self._select_address_if_focused)
            elif etype == QEvent.Type.FocusOut:
                set_prop(self.address_pill, "focused", "false")
                self._update_address_display(force=True)
            elif etype == QEvent.Type.KeyPress and event.key() == Qt.Key.Key_Escape:
                self.address_edit.clearFocus()
                self.setFocus(Qt.FocusReason.OtherFocusReason)
                return True
        elif watched is self.find_edit:
            if etype == QEvent.Type.KeyPress:
                key = event.key()
                if key == Qt.Key.Key_Escape:
                    self._hide_find()
                    return True
                if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                    backwards = bool(event.modifiers() & Qt.KeyboardModifier.ShiftModifier)
                    self._find_step(-1 if backwards else 1)
                    return True
        return super().eventFilter(watched, event)

    def _select_address_if_focused(self) -> None:
        if self.address_edit.hasFocus():
            self.address_edit.selectAll()

    def _toggle_bookmark_active(self) -> None:
        if not self._can_bookmark_active():
            self._toast("Esta página no se puede guardar en marcadores")
            return
        tab = self.active_tab
        assert tab is not None
        url = tab.url
        if self.db.is_bookmarked(url):
            self.db.remove_bookmark(url)
            self._toast("Quitado de marcadores")
        else:
            title = tab.title if tab.title not in ("", "Nueva pestaña") else (host_of(url) or url)
            self.db.add_bookmark(url, title)
            self._toast("Añadido a marcadores")
        self._update_star()

    def _copy_text(self, text: str, message_text: str) -> None:
        clipboard = QGuiApplication.clipboard()
        if clipboard is not None:
            clipboard.setText(text)
        self._toast(message_text)

    def _copy_current_link(self) -> None:
        tab = self.active_tab
        if tab is None or not self._can_bookmark_active():
            self._toast("No hay un enlace de página para copiar")
            return
        self._copy_text(tab.url, "Enlace copiado")

    def _search_in_new_tab(self, text: str) -> None:
        query = (text or "").strip()
        if not query:
            return
        url = search_url(query, self.settings.get("search_engine", "google"))
        self.new_tab(url=url, activate=True, homepage_default=False)

    # ------------------------------------------------------------------ #
    # Recargar, zoom e historial
    # ------------------------------------------------------------------ #
    def _reload_active(self) -> None:
        tab = self.active_tab
        if tab is None:
            return
        if tab.loading and tab.view is not None:
            tab.view.stop()
            return
        if tab.showing_error and (tab.error_url or tab.url):
            self._retry_tab(tab)
            return
        if tab.view is not None and tab.stack.currentWidget() is tab.view:
            tab.view.reload()
            return
        if tab.showing_start and tab.start_page is not None:
            tab.start_page.refresh(tab.private)
            self._update_ui()

    def _apply_zoom(self, tab: Tab, value: float) -> None:
        factor = max(0.5, min(2.0, round(value, 2)))
        tab.zoom = factor
        if tab.view is not None:
            tab.view.setZoomFactor(factor)
        self._toast(f"Zoom: {int(round(factor * 100))} %")

    def _zoom_in(self) -> None:
        tab = self.active_tab
        if tab is not None and tab.view is not None and not tab.showing_start:
            self._apply_zoom(tab, tab.zoom + 0.1)

    def _zoom_out(self) -> None:
        tab = self.active_tab
        if tab is not None and tab.view is not None and not tab.showing_start:
            self._apply_zoom(tab, tab.zoom - 0.1)

    def _zoom_reset(self) -> None:
        tab = self.active_tab
        if tab is not None and tab.view is not None and not tab.showing_start:
            self._apply_zoom(tab, 1.0)

    # ------------------------------------------------------------------ #
    # Buscar en la página
    # ------------------------------------------------------------------ #
    def show_find(self) -> None:
        tab = self.active_tab
        if (
            tab is None
            or tab.view is None
            or tab.showing_start
            or tab.showing_error
            or tab.loading
        ):
            self._toast("Abre una página para buscar en ella")
            return
        self._dismiss_transient()
        for panel in self.panels:
            if panel.isVisible():
                panel.close_now()
        if self._fs_tab is not None:
            self._exit_fullscreen(self._fs_tab)
        self._find_query = ""
        self.find_edit.blockSignals(True)
        self.find_edit.clear()
        self.find_edit.blockSignals(False)
        self.find_count.setText("")
        self.find_bar.show()
        self.find_edit.setFocus(Qt.FocusReason.ShortcutFocusReason)

    def _hide_find(self) -> None:
        if not self.find_bar.isVisible():
            return
        tab = self.active_tab
        self._find_query = ""
        self.find_edit.blockSignals(True)
        self.find_edit.clear()
        self.find_edit.blockSignals(False)
        self.find_count.setText("")
        self.find_bar.hide()
        if tab is not None and tab.page is not None and not tab.closed:
            try:
                tab.page.findText("")
            except RuntimeError:
                pass
        self.setFocus(Qt.FocusReason.OtherFocusReason)

    def _on_find_text_changed(self, text: str) -> None:
        tab = self.active_tab
        self._find_query = text
        if tab is None or tab.page is None or tab.closed:
            return
        if not text:
            self.find_count.setText("")
            try:
                tab.page.findText("")
            except RuntimeError:
                pass
            return
        try:
            tab.page.findText(text)
        except RuntimeError:
            pass

    def _find_step(self, direction: int) -> None:
        tab = self.active_tab
        text = self.find_edit.text()
        if not text or tab is None or tab.page is None or tab.closed:
            return
        flags = QWebEnginePage.FindFlag(0)
        if direction < 0:
            flags = QWebEnginePage.FindFlag.FindBackward
        try:
            tab.page.findText(text, flags)
        except RuntimeError:
            pass

    def _on_find_finished(self, tab: Tab, result) -> None:
        if tab is not self.active_tab or not self.find_bar.isVisible() or tab.closed:
            return
        if not self._find_query:
            self.find_count.setText("")
            return
        try:
            total = int(result.numberOfMatches())
            active = int(result.activeMatch())
        except Exception:
            return
        if total <= 0:
            self.find_count.setText("Sin resultados")
        else:
            # activeMatch() es el índice (0 según la primera coincidencia).
            index = active if 1 <= active <= total else (active + 1 if active >= 0 else 1)
            if active == 0 and total >= 1:
                index = 1
            self.find_count.setText(f"{index} de {total}")

    # ------------------------------------------------------------------ #
    # Menú contextual de la vista web
    # ------------------------------------------------------------------ #
    def _on_view_context_menu(self, tab: Tab, pos: QPoint) -> None:
        view = tab.view
        if view is None or not self._valid_tab(tab):
            return
        try:
            request = view.lastContextMenuRequest()
        except Exception:
            request = None
        menu = QMenu(view)

        def add(text: str, callback, enabled: bool = True):
            action = menu.addAction(text)
            action.setEnabled(bool(enabled))
            action.triggered.connect(lambda _checked=False, cb=callback: cb())
            return action

        link = request.linkUrl() if request is not None else QUrl()
        media = request.mediaUrl() if request is not None else QUrl()
        selected = (request.selectedText() or "").strip() if request is not None else ""
        editable = bool(request.isContentEditable()) if request is not None else False

        added = False
        link_ok = link.isValid() and link.scheme().lower() in ("http", "https")
        if link_ok:
            link_str = link.toString()
            add("Abrir en nueva pestaña", lambda u=link_str: self.new_tab(url=u, homepage_default=False))
            add(
                "Abrir en pestaña privada",
                lambda u=link_str: self.new_tab(url=u, private=True, homepage_default=False),
            )
            add("Copiar enlace", lambda u=link_str: self._copy_text(u, "Enlace copiado"))
            menu.addSeparator()
            added = True

        media_ok = (
            media.isValid()
            and media.scheme().lower() in ("http", "https")
            and (not link_ok or media != link)
        )
        if media_ok and request is not None:
            media_str = media.toString()
            is_image = request.mediaType() == QWebEngineContextMenuRequest.MediaType.MediaTypeImage
            add(
                "Abrir imagen en nueva pestaña" if is_image else "Abrir contenido en nueva pestaña",
                lambda u=media_str: self.new_tab(url=u, homepage_default=False),
            )
            add(
                "Copiar dirección del contenido",
                lambda u=media_str: self._copy_text(u, "Dirección copiada"),
            )
            menu.addSeparator()
            added = True

        if editable and request is not None:
            page = view.page()
            flags = request.editFlags()
            EF = QWebEngineContextMenuRequest.EditFlag

            def can(flag) -> bool:
                try:
                    return bool(flags & flag)
                except Exception:
                    return False

            WA = QWebEnginePage.WebAction
            add("Cortar", lambda p=page: p.triggerAction(WA.Cut), can(EF.CanCut))
            add("Copiar", lambda p=page: p.triggerAction(WA.Copy), can(EF.CanCopy))
            add("Pegar", lambda p=page: p.triggerAction(WA.Paste), can(EF.CanPaste))
            add("Seleccionar todo", lambda p=page: p.triggerAction(WA.SelectAll), can(EF.CanSelectAll))
            added = True
        elif selected:
            add("Copiar", lambda s=selected: self._copy_text(s, "Texto copiado"))
            short = selected if len(selected) <= 24 else selected[:24] + "…"
            add(f"Buscar «{short}» en la web", lambda s=selected: self._search_in_new_tab(s))
            added = True

        if added:
            menu.addSeparator()
        history = view.history()
        add("Atrás", self._go_back, history.canGoBack())
        add("Adelante", self._go_forward, history.canGoForward())
        add("Recargar", self._reload_active)
        menu.exec(view.mapToGlobal(pos))

    # ------------------------------------------------------------------ #
    # Menú, pestañas y paneles
    # ------------------------------------------------------------------ #
    def _dismiss_transient(self) -> None:
        if self.menu_sheet.isVisible():
            self.menu_sheet.dismiss()

    def _menu_context(self) -> dict:
        can_bookmark = self._can_bookmark_active()
        bookmarked = bool(can_bookmark and self.active_tab is not None and self.db.is_bookmarked(self.active_tab.url))
        tab = self.active_tab
        can_search = bool(tab is not None and tab.view is not None and not tab.showing_start and not tab.showing_error)
        return {
            "can_bookmark": can_bookmark,
            "bookmarked": bookmarked,
            "can_search": can_search,
            "can_copy": can_bookmark,
            "desktop": self.settings.get("desktop_sites", "0") == "1",
        }

    def open_menu(self) -> None:
        if self._closing:
            return
        if self.tabs_overlay.isVisible():
            self.tabs_overlay.dismiss()
        if self.address_edit.hasFocus():
            self.address_edit.clearFocus()
        self._update_star()
        self.menu_sheet.open_menu(self._menu_context())

    def _tab_infos(self) -> list[dict]:
        infos: list[dict] = []
        for tab in self.tabs:
            url = tab.display_url
            title = tab.title or ("Nueva pestaña" if tab.showing_start or not url else "")
            infos.append(
                {
                    "tab": tab,
                    "title": title or "Nueva pestaña",
                    "url": url,
                    "host": host_of(url) or ("Página de inicio" if not url else pretty_url(url)),
                    "initial": site_initial(url, title) if url else "•",
                    "private": tab.private,
                    "active": tab is self.active_tab,
                }
            )
        return infos

    def open_tabs(self) -> None:
        if self._closing:
            return
        self._dismiss_transient()
        if self.address_edit.hasFocus():
            self.address_edit.clearFocus()
        self.tabs_overlay.open_overlay(self._tab_infos())

    def _on_tab_card_selected(self, tab: Tab) -> None:
        self.tabs_overlay.dismiss()
        self._activate_tab(tab)
        self.setFocus(Qt.FocusReason.OtherFocusReason)

    def _on_tab_card_closed(self, tab: Tab) -> None:
        self.close_tab(tab)
        if self.tabs_overlay.isVisible():
            scroll_value = self.tabs_overlay.scroll.verticalScrollBar().value()
            self.tabs_overlay.refresh(self._tab_infos())
            QTimer.singleShot(0, lambda v=scroll_value: self._restore_tabs_scroll(v))

    def _restore_tabs_scroll(self, value: int) -> None:
        if self.tabs_overlay.isVisible():
            bar = self.tabs_overlay.scroll.verticalScrollBar()
            bar.setValue(min(value, bar.maximum()))

    def _on_tabs_overlay_new_tab(self) -> None:
        self.tabs_overlay.dismiss()
        self.new_tab(focus_address=True)

    def _on_tabs_overlay_new_private(self) -> None:
        self.tabs_overlay.dismiss()
        self.new_tab(private=True, focus_address=True)

    def _on_tabs_overlay_dismissed(self) -> None:
        self.setFocus(Qt.FocusReason.OtherFocusReason)

    def open_panel(self, panel) -> None:
        if self._closing:
            return
        self._dismiss_transient()
        if self.tabs_overlay.isVisible():
            self.tabs_overlay.dismiss()
        if self._fs_tab is not None:
            self._exit_fullscreen(self._fs_tab)
        if self.address_edit.hasFocus():
            self.address_edit.clearFocus()
        for other in self.panels:
            if other is not panel and other.isVisible():
                other.close_now()
        if panel is self.settings_panel:
            panel.set_values(self.settings)
        if panel is self.security_panel:
            panel.refresh(self._security_state())
        if panel is self.history_panel:
            panel.populate()
        panel.setGeometry(self.root.rect())
        panel.open_page()

    def _on_panel_closed(self) -> None:
        if self._closing:
            return
        tab = self.active_tab
        if tab is not None and tab.showing_start and tab.start_page is not None:
            tab.start_page.refresh(tab.private)
        self._update_ui()
        self.setFocus(Qt.FocusReason.OtherFocusReason)

    def _on_panel_open_url(self, url: str) -> None:
        for panel in self.panels:
            if panel.isVisible():
                panel.close_now()
        target = self._clean_target(url)
        if not target or target == "about:blank":
            return
        tab = self.active_tab
        if tab is None:
            self.new_tab(url=target, homepage_default=False)
        else:
            self._navigate_tab(tab, target)

    def _on_history_changed(self) -> None:
        self._refresh_start_pages()

    def _on_bookmarks_changed(self) -> None:
        self._update_star()

    def _refresh_start_pages(self) -> None:
        for tab in self.tabs:
            if tab.start_page is not None:
                tab.start_page.refresh(tab.private)

    # ------------------------------------------------------------------ #
    # Ajustes
    # ------------------------------------------------------------------ #
    def _on_setting_engine_changed(self, value: str) -> None:
        if value not in SEARCH_ENGINES or value == self.settings.get("search_engine"):
            return
        self.settings["search_engine"] = value
        self.db.set_setting("search_engine", value)
        self._toast(f"Motor de búsqueda: {SEARCH_ENGINES[value]['name']}")

    def _on_setting_theme_changed(self, value: str) -> None:
        if value not in _SETTING_THEMES or value == self.settings.get("theme"):
            return
        self.settings["theme"] = value
        self.db.set_setting("theme", value)
        self._apply_theme()

    def _on_system_scheme_changed(self, *_args) -> None:
        if self.settings.get("theme") == "system" and not self._closing:
            self._apply_theme()

    def _apply_theme(self) -> None:
        resolved = theme.resolve_theme(self.settings.get("theme", "system"))
        theme.set_active_theme(resolved)
        app = QGuiApplication.instance()
        if app is not None:
            _ensure_stylesheet(app)
        bg = QColor(theme.colors()["bg"])
        for tab in self.tabs:
            if tab.page is not None:
                try:
                    tab.page.setBackgroundColor(bg)
                except RuntimeError:
                    pass
        icons.refresh_icons(self.root)
        for widget in [self.root, *self.root.findChildren(QWidget)]:
            widget.update()
        self._update_ui()

    def _set_desktop_sites(self, enabled: bool) -> None:
        value = "1" if enabled else "0"
        if value == self.settings.get("desktop_sites"):
            return
        self.settings["desktop_sites"] = value
        self.db.set_setting("desktop_sites", value)
        self._apply_user_agent(reload=True)
        self.settings_panel.site_seg.set_value("desktop" if enabled else "mobile")
        self._toast(
            "Sitios de escritorio activados. Recargando pestañas…"
            if enabled
            else "Sitios móviles activados. Recargando pestañas…"
        )

    def _on_setting_homepage_changed(self, value: str) -> None:
        parsed = "start" if value == "start" else normalize_url_only(value)
        if parsed is None or parsed == self.settings.get("homepage"):
            return
        self.settings["homepage"] = parsed
        self.db.set_setting("homepage", parsed)
        self._toast(
            "Página de inicio: página integrada"
            if parsed == "start"
            else f"Página de inicio: {pretty_url(parsed)}"
        )

    def _apply_user_agent(self, reload: bool = False) -> None:
        desktop = self.settings.get("desktop_sites", "0") == "1"
        user_agent = DESKTOP_UA if desktop else MOBILE_UA
        for profile in (self.persistent_profile, self.private_profile):
            profile.setHttpUserAgent(user_agent)
        if not reload:
            return
        for tab in self.tabs:
            if tab.view is None or tab.private and tab.closed:
                continue
            if tab.loading or tab.showing_start or tab.error_url is not None:
                continue
            try:
                current = tab.view.url().toString()
            except RuntimeError:
                continue
            if is_recordable_url(current) and current == tab.url:
                tab.view.reload()

    def _on_clear_history_requested(self) -> None:
        ok = confirm(
            self,
            "Borrar historial",
            "¿Seguro que quieres borrar todo el historial de navegación?\n\nEsta acción no se puede deshacer.",
            "Borrar todo",
            danger=True,
        )
        if not ok:
            return
        self._clear_history_now()

    def _clear_history_now(self) -> None:
        self.db.clear_history()
        self._refresh_start_pages()
        if self.history_panel.isVisible():
            self.history_panel.populate()
        self._toast("Historial borrado")

    def _on_clear_cache_requested(self) -> None:
        ok = confirm(
            self,
            "Borrar caché y cookies",
            "Se borrarán la caché, las cookies y los datos de los sitios guardados en este dispositivo. "
            "Es posible que tengas que volver a iniciar sesión en tus sitios.\n\n¿Quieres continuar?",
            "Borrar todo",
            danger=True,
        )
        if not ok:
            return
        self._clear_browsing_data()
        self._toast("Caché y cookies borrados")

    # ------------------------------------------------------------------ #
    # Seguridad
    # ------------------------------------------------------------------ #
    def _apply_security_settings(self) -> None:
        custom = parse_blocklist(self.settings.get("blocklist", "[]"))
        block_trackers = self.settings.get("block_trackers", "1") == "1"
        https_only = self.settings.get("https_only", "1") == "1"
        send_dnt = self.settings.get("send_dnt", "1") == "1"
        for interceptor in self._interceptors:
            interceptor.configure(
                block_trackers=block_trackers,
                https_only=https_only,
                send_dnt=send_dnt,
                blocklist=custom,
            )
        self._refresh_security_panel()
        if getattr(self, "security_icon", None) is not None:
            self._update_security_icon()

    def _security_state(self) -> dict:
        return {
            "block_trackers": self.settings.get("block_trackers") == "1",
            "https_only": self.settings.get("https_only") == "1",
            "send_dnt": self.settings.get("send_dnt") == "1",
            "clear_on_exit": self.settings.get("clear_on_exit") == "1",
            "blocked_session": self._blocked_session,
            "blocklist": parse_blocklist(self.settings.get("blocklist", "[]")),
            "permissions": self.db.list_site_permissions(),
        }

    def _refresh_security_panel(self) -> None:
        panel = getattr(self, "security_panel", None)
        if panel is not None and panel.isVisible() and not self._db_closed:
            panel.refresh(self._security_state())

    def _on_request_blocked(self, host: str, reason: str, url: str) -> None:
        if self._closing:
            return
        self._blocked_session += 1
        self._blocked_by_host[host] = self._blocked_by_host.get(host, 0) + 1
        now = time.monotonic()
        panel = getattr(self, "security_panel", None)
        if panel is not None and panel.isVisible() and now - self._last_panel_refresh > 0.3:
            self._last_panel_refresh = now
            self._refresh_security_panel()
        if now - self._last_block_toast < 3.0:
            return
        self._last_block_toast = now
        if reason == "custom":
            text = f"Bloqueado por tu lista: {host}"
        else:
            text = f"Rastreador bloqueado: {host}"
        self._toast(text)
        if getattr(self, "security_icon", None) is not None:
            self._update_security_icon()

    def _on_security_setting_changed(self, key: str, checked: bool) -> None:
        if key not in _SECURITY_TOGGLES:
            return
        value = "1" if checked else "0"
        if self.settings.get(key) == value:
            return
        self.settings[key] = value
        self.db.set_setting(key, value)
        self._apply_security_settings()
        messages = {
            ("block_trackers", "1"): "Bloqueo de rastreadores y anuncios activado",
            ("block_trackers", "0"): "Bloqueo de rastreadores desactivado",
            ("https_only", "1"): "HTTPS obligatorio activado",
            ("https_only", "0"): "HTTPS obligatorio desactivado",
            ("send_dnt", "1"): "Do Not Track activado",
            ("send_dnt", "0"): "Do Not Track desactivado",
            ("clear_on_exit", "1"): "Cookies y caché se borrarán al salir",
            ("clear_on_exit", "0"): "Borrado al salir desactivado",
        }
        self._toast(messages.get((key, value), "Seguridad actualizada"))
        if key == "https_only" and checked:
            self._upgrade_active_http()

    def _upgrade_active_http(self) -> None:
        tab = self.active_tab
        if (
            tab is None
            or tab.view is None
            or tab.showing_start
            or tab.showing_error
            or tab.loading
        ):
            return
        target = upgrade_https_url(tab.url, True)
        if target and target != tab.url:
            self._navigate_tab(tab, target)

    def _on_blocklist_add(self, domain: str) -> None:
        normalized = normalize_block_domain(domain)
        if not normalized:
            return
        domain = normalized
        domains = parse_blocklist(self.settings.get("blocklist", "[]"))
        if domain in domains:
            self._toast(f"{domain} ya está en tu lista de bloqueo")
            return
        domains.append(domain)
        self.settings["blocklist"] = json.dumps(domains, ensure_ascii=False)
        self.db.set_setting("blocklist", self.settings["blocklist"])
        self._apply_security_settings()
        self._toast(f"Dominio bloqueado: {domain}")

    def _on_blocklist_remove(self, domain: str) -> None:
        domains = parse_blocklist(self.settings.get("blocklist", "[]"))
        if domain not in domains:
            return
        domains = [item for item in domains if item != domain]
        self.settings["blocklist"] = json.dumps(domains, ensure_ascii=False)
        self.db.set_setting("blocklist", self.settings["blocklist"])
        self._apply_security_settings()
        self._toast(f"Dominio desbloqueado: {domain}")

    def _on_permission_revoked(self, origin: str, permission: str) -> None:
        self.db.clear_site_permission(origin, permission)
        self._refresh_security_panel()
        self._toast(f"Permiso revocado para {host_of(origin) or origin}")

    def _on_clear_permissions(self) -> None:
        if self.db.permission_count() == 0:
            return
        ok = confirm(
            self,
            "Revocar permisos",
            "Se olvidarán todos los permisos de sitios que hayas recordado.\n\n¿Quieres continuar?",
            "Revocar todos",
            danger=True,
        )
        if not ok:
            return
        self.db.clear_site_permissions()
        self._refresh_security_panel()
        self._toast("Permisos de sitios revocados")

    def _on_apps_changed(self) -> None:
        self._refresh_start_pages()

    def _clear_browsing_data(self) -> None:
        for profile in (self.persistent_profile, self.private_profile):
            try:
                store = profile.cookieStore()
                if store is not None:
                    store.deleteAllCookies()
            except Exception:
                pass
            try:
                profile.clearHttpCache()
            except Exception:
                pass
            try:
                profile.clearAllVisitedLinks()
            except Exception:
                pass

    def _clear_private_data(self) -> None:
        try:
            store = self.private_profile.cookieStore()
            if store is not None:
                store.deleteAllCookies()
        except Exception:
            pass
        try:
            self.private_profile.clearHttpCache()
        except Exception:
            pass
        try:
            self.private_profile.clearAllVisitedLinks()
        except Exception:
            pass

    # ------------------------------------------------------------------ #
    # Avisos flotantes
    # ------------------------------------------------------------------ #
    def _toast_bottom_y(self) -> int:
        height = self.root.height()
        if self.bottom_bar.isVisible() and not self.fs_exit.isVisible():
            return height - self.bottom_bar.height() - 10
        return height - 16

    def _toast(self, text: str, danger: bool = False) -> None:
        if self._closing:
            return
        self.toast.popup(text, self.root.width(), self._toast_bottom_y(), danger=danger)

    # ------------------------------------------------------------------ #
    # Eventos de ventana
    # ------------------------------------------------------------------ #
    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        QTimer.singleShot(0, self._layout_overlays)

    def _layout_overlays(self) -> None:
        if self._closing:
            return
        rect = self.root.rect()
        for overlay in [*self.panels, self.tabs_overlay]:
            if overlay.isVisible():
                overlay.setGeometry(rect)
        if self.menu_sheet.isVisible():
            self.menu_sheet.reposition()
        if self.fs_exit.isVisible():
            self._position_fs_exit()
        if self.toast.isVisible():
            self.toast.reposition(rect.width(), self._toast_bottom_y())

    def keyPressEvent(self, event) -> None:  # noqa: N802
        if event.key() == Qt.Key.Key_Escape and self._handle_escape():
            event.accept()
            return
        super().keyPressEvent(event)

    def _handle_escape(self) -> bool:
        if self.find_bar.isVisible():
            self._hide_find()
            return True
        for panel in reversed(self.panels):
            if panel.isVisible():
                panel.close_page()
                return True
        if self.menu_sheet.isVisible():
            self.menu_sheet.dismiss()
            self.setFocus(Qt.FocusReason.OtherFocusReason)
            return True
        if self.tabs_overlay.isVisible():
            self.tabs_overlay.dismiss()
            self.setFocus(Qt.FocusReason.OtherFocusReason)
            return True
        if self._fs_tab is not None:
            self._exit_fullscreen(self._fs_tab)
            return True
        if self.address_edit.hasFocus():
            self.address_edit.clearFocus()
            return True
        return False

    def closeEvent(self, event) -> None:  # noqa: N802
        if self._closing:
            event.accept()
            return
        self._closing = True
        try:
            self._timer_session.stop()
        except Exception:
            pass
        try:
            self._save_session_now()
        except Exception:
            pass
        try:
            self.download_manager.shutdown()
        except Exception:
            pass
        try:
            self._clear_private_data()
        except Exception:
            pass
        if self.settings.get("clear_on_exit") == "1":
            try:
                self._clear_browsing_data()
            except Exception:
                pass
            try:
                self.db.set_setting("borrar_perfil_al_inicio", "1")
            except Exception:
                pass
        try:
            self.db.close()
        except Exception:
            pass
        self._db_closed = True
        for panel in self.panels:
            try:
                panel.close_now()
            except Exception:
                pass
        event.accept()

    def _save_session_now(self) -> None:
        items, active = self._session_snapshot()
        self.db.set_setting("session_tabs", json.dumps(items, ensure_ascii=False))
        self.db.set_setting("session_active", str(active))
