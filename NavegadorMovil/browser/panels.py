"""Paneles de historial, marcadores, descargas y configuración."""

from __future__ import annotations

from collections import OrderedDict

from PySide6.QtCore import QEasingCurve, QEvent, QPoint, QPropertyAnimation, Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from . import icons
from .config import CONTACT_EMAIL, SEARCH_ENGINES, VERSION
from .downloads import DownloadEntry, DownloadManager
from .storage import Database
from .urlutils import (
    date_heading,
    day_key,
    format_bytes,
    friendly_time,
    host_of,
    parse_homepage,
    pretty_url,
    site_initial,
)
from .widgets import (
    ClickableFrame,
    ElidedLabel,
    EmptyState,
    MenuRow,
    SegmentedControl,
    SettingChoiceRow,
    clear_layout,
    confirm,
    hline,
    icon_button,
    set_prop,
    text_button,
)


# =========================================================================== #
# Barra de búsqueda reutilizable
# =========================================================================== #

class SearchBar(QFrame):
    textChanged = Signal(str)

    def __init__(self, placeholder: str, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("searchBar")
        self.setFixedHeight(44)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 2, 12, 2)
        layout.setSpacing(8)
        icon = QLabel()
        icon.setFixedSize(20, 20)
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icons.apply_icon(icon, "search", "muted", 18)
        self.edit = QLineEdit()
        self.edit.setObjectName("searchInput")
        self.edit.setPlaceholderText(placeholder)
        self.edit.setClearButtonEnabled(False)
        self.edit.installEventFilter(self)
        self.edit.textChanged.connect(self.textChanged.emit)
        layout.addWidget(icon)
        layout.addWidget(self.edit, 1)

    def eventFilter(self, obj, event) -> bool:  # noqa: N802
        if obj is self.edit:
            if event.type() == QEvent.Type.FocusIn:
                set_prop(self, "focused", "true")
            elif event.type() == QEvent.Type.FocusOut:
                set_prop(self, "focused", "false")
        return super().eventFilter(obj, event)

    def text(self) -> str:
        return self.edit.text()

    def clear(self) -> None:
        self.edit.clear()


# =========================================================================== #
# Base de páginas completas con animación de deslizamiento
# =========================================================================== #

class FullPageOverlay(QWidget):
    closed = Signal()

    def __init__(self, title: str, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("fullPage")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.hide()
        self._anim: QPropertyAnimation | None = None
        self._closing = False

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        header = QFrame()
        header.setObjectName("pageHeader")
        hl = QHBoxLayout(header)
        hl.setContentsMargins(8, 10, 10, 10)
        hl.setSpacing(4)
        self.back_btn = icon_button("back", "nav", 22, 44, "navButton", "Volver")
        self.back_btn.clicked.connect(self.close_page)
        self.title_label = QLabel(title)
        self.title_label.setObjectName("pageTitle")
        self.header_actions = QHBoxLayout()
        self.header_actions.setContentsMargins(0, 0, 0, 0)
        self.header_actions.setSpacing(2)
        hl.addWidget(self.back_btn)
        hl.addWidget(self.title_label)
        hl.addStretch(1)
        hl.addLayout(self.header_actions)
        layout.addWidget(header)

        self.body = QVBoxLayout()
        self.body.setContentsMargins(0, 0, 0, 0)
        self.body.setSpacing(0)
        layout.addLayout(self.body, 1)

    def add_header_action(self, widget: QWidget) -> None:
        self.header_actions.addWidget(widget)

    # Hooks
    def on_open(self) -> None:
        pass

    def on_closed(self) -> None:
        pass

    # Animación
    def open_page(self) -> None:
        if self._anim is not None:
            self._anim.stop()
        self._closing = False
        parent = self.parentWidget()
        self.setGeometry(parent.rect())
        self.on_open()
        icons.refresh_icons(self)
        self.move(max(1, parent.width()), 0)
        self.show()
        self.raise_()
        self.setFocus(Qt.FocusReason.OtherFocusReason)
        self._animate(QPoint(0, 0), 220, self._on_open_finished)

    def _on_open_finished(self) -> None:
        self._anim = None

    def close_page(self) -> None:
        if not self.isVisible() or self._closing:
            return
        self._closing = True
        if self._anim is not None:
            self._anim.stop()
        self._animate(QPoint(max(1, self.width()), 0), 180, self._finish_close)

    def _finish_close(self) -> None:
        self._anim = None
        self._closing = False
        self.hide()
        self.move(0, 0)
        self.on_closed()
        self.closed.emit()

    def close_now(self) -> None:
        """Cierra sin animación (al abrir otra página o cambiar de ventana)."""
        if self._anim is not None:
            self._anim.stop()
            self._anim = None
        was_visible = self.isVisible()
        self._closing = False
        self.hide()
        self.move(0, 0)
        if was_visible:
            self.on_closed()
            self.closed.emit()

    def _animate(self, end: QPoint, duration: int, on_finished) -> None:
        anim = QPropertyAnimation(self, b"pos", self)
        anim.setDuration(duration)
        anim.setStartValue(self.pos())
        anim.setEndValue(end)
        anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        anim.finished.connect(on_finished)
        anim.start()
        self._anim = anim


# =========================================================================== #
# Historial
# =========================================================================== #

class HistoryRow(ClickableFrame):
    openRequested = Signal(str)
    deleteRequested = Signal(int)

    def __init__(self, row: dict, parent: QWidget | None = None):
        super().__init__(parent, "listRow")
        url = row["url"]
        title = row.get("title") or ""
        vid = int(row["id"])
        self.url = url

        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 8, 4, 8)
        layout.setSpacing(10)

        avatar = QLabel()
        avatar.setFixedSize(38, 38)
        avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        avatar.setPixmap(icons.avatar_pixmap(site_initial(url, title), 38, seed=url))

        texts = QVBoxLayout()
        texts.setContentsMargins(0, 0, 0, 0)
        texts.setSpacing(1)
        title_label = ElidedLabel(title or host_of(url) or pretty_url(url), objectName="listTitle")
        sub_label = ElidedLabel(pretty_url(url), objectName="listSub")
        texts.addWidget(title_label)
        texts.addWidget(sub_label)

        right = QVBoxLayout()
        right.setContentsMargins(0, 0, 0, 0)
        right.setSpacing(0)
        time_label = QLabel(friendly_time(row["visited_at"]))
        time_label.setObjectName("listTime")
        time_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        del_btn = icon_button("trash", "muted", 16, 32, "rowButton", "Eliminar del historial")
        del_btn.clicked.connect(lambda: self.deleteRequested.emit(vid))
        right.addWidget(time_label, 0, Qt.AlignmentFlag.AlignRight)
        right.addWidget(del_btn, 0, Qt.AlignmentFlag.AlignRight)

        layout.addWidget(avatar)
        layout.addLayout(texts, 1)
        layout.addLayout(right)

        self.clicked.connect(lambda: self.openRequested.emit(url))


class HistoryPanel(FullPageOverlay):
    openUrl = Signal(str)
    historyChanged = Signal()
    notified = Signal(str)

    def __init__(self, db: Database, parent: QWidget | None = None):
        super().__init__("Historial", parent)
        self.db = db

        self.clear_btn = text_button("Borrar todo", danger=True)
        self.clear_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.clear_btn.clicked.connect(self._clear_all)
        self.add_header_action(self.clear_btn)

        search_wrap = QWidget()
        sw = QVBoxLayout(search_wrap)
        sw.setContentsMargins(16, 12, 16, 4)
        sw.setSpacing(0)
        self.search = SearchBar("Buscar en el historial")
        self.search.textChanged.connect(self._on_search_changed)
        sw.addWidget(self.search)
        self.body.addWidget(search_wrap)

        self.scroll = QScrollArea()
        self.scroll.setObjectName("panelScroll")
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.viewport().setAutoFillBackground(False)
        self.content = QWidget()
        self.content.setObjectName("panelContent")
        self.content.setAutoFillBackground(False)
        self.list_layout = QVBoxLayout(self.content)
        self.list_layout.setContentsMargins(16, 8, 16, 24)
        self.list_layout.setSpacing(0)
        self.scroll.setWidget(self.content)
        self.body.addWidget(self.scroll, 1)
        self._search_timer = None

    def on_open(self) -> None:
        self.search.clear()
        self.populate()

    def _on_search_changed(self, _text: str) -> None:
        self.populate()

    def populate(self) -> None:
        query = self.search.text().strip()
        rows = self.db.recent_visits(query=query or None)
        self.clear_btn.setEnabled(self.db.history_count() > 0)
        clear_layout(self.list_layout)

        if not rows:
            if query:
                empty = EmptyState("search", "Sin resultados", f"No hay páginas en el historial que coincidan con «{query}».")
            else:
                empty = EmptyState("clock", "Aún no hay historial", "Las páginas que visites aparecerán aquí.")
            self.list_layout.addWidget(empty)
            self.list_layout.addStretch(1)
            return

        groups: "OrderedDict[str, list[dict]]" = OrderedDict()
        for row in rows:
            groups.setdefault(day_key(row["visited_at"]), []).append(row)

        for items in groups.values():
            heading = QLabel(date_heading(items[0]["visited_at"]))
            heading.setObjectName("groupHeading")
            heading.setContentsMargins(4, 12, 4, 6)
            self.list_layout.addWidget(heading)

            card = QFrame()
            card.setObjectName("groupCard")
            cv = QVBoxLayout(card)
            cv.setContentsMargins(4, 4, 4, 4)
            cv.setSpacing(0)
            for index, row in enumerate(items):
                if index:
                    cv.addWidget(hline())
                item = HistoryRow(row)
                item.openRequested.connect(self.openUrl.emit)
                item.deleteRequested.connect(self._delete_visit)
                cv.addWidget(item)
            self.list_layout.addWidget(card)
        self.list_layout.addStretch(1)

    def _delete_visit(self, visit_id: int) -> None:
        self.db.delete_visit(visit_id)
        self.populate()
        self.historyChanged.emit()

    def _clear_all(self) -> None:
        if self.db.history_count() == 0:
            return
        ok = confirm(
            self.window(),
            "Borrar historial",
            "¿Seguro que quieres borrar todo el historial de navegación?\n\nEsta acción no se puede deshacer.",
            "Borrar todo",
            danger=True,
        )
        if not ok:
            return
        self.db.clear_history()
        self.search.clear()
        self.populate()
        self.historyChanged.emit()
        self.notified.emit("Historial borrado")


# =========================================================================== #
# Marcadores
# =========================================================================== #

class BookmarkRow(ClickableFrame):
    openRequested = Signal(str)
    removeRequested = Signal(str)

    def __init__(self, row: dict, parent: QWidget | None = None):
        super().__init__(parent, "listRow")
        url = row["url"]
        title = row.get("title") or ""

        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 8, 4, 8)
        layout.setSpacing(10)

        avatar = QLabel()
        avatar.setFixedSize(38, 38)
        avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        avatar.setPixmap(icons.avatar_pixmap(site_initial(url, title), 38, seed=url))

        texts = QVBoxLayout()
        texts.setContentsMargins(0, 0, 0, 0)
        texts.setSpacing(1)
        texts.addWidget(ElidedLabel(title or host_of(url) or pretty_url(url), objectName="listTitle"))
        texts.addWidget(ElidedLabel(pretty_url(url), objectName="listSub"))

        remove_btn = icon_button("star_fill", "amber", 18, 36, "rowButton", "Quitar de marcadores")
        remove_btn.clicked.connect(lambda: self.removeRequested.emit(url))

        layout.addWidget(avatar)
        layout.addLayout(texts, 1)
        layout.addWidget(remove_btn)

        self.clicked.connect(lambda: self.openRequested.emit(url))


class BookmarksPanel(FullPageOverlay):
    openUrl = Signal(str)
    bookmarksChanged = Signal()

    def __init__(self, db: Database, parent: QWidget | None = None):
        super().__init__("Marcadores", parent)
        self.db = db

        search_wrap = QWidget()
        sw = QVBoxLayout(search_wrap)
        sw.setContentsMargins(16, 12, 16, 4)
        sw.setSpacing(0)
        self.search = SearchBar("Buscar en marcadores")
        self.search.textChanged.connect(self._on_search_changed)
        sw.addWidget(self.search)
        self.body.addWidget(search_wrap)

        self.scroll = QScrollArea()
        self.scroll.setObjectName("panelScroll")
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.viewport().setAutoFillBackground(False)
        self.content = QWidget()
        self.content.setObjectName("panelContent")
        self.content.setAutoFillBackground(False)
        self.list_layout = QVBoxLayout(self.content)
        self.list_layout.setContentsMargins(16, 8, 16, 24)
        self.list_layout.setSpacing(0)
        self.scroll.setWidget(self.content)
        self.body.addWidget(self.scroll, 1)

    def on_open(self) -> None:
        self.search.clear()
        self.populate()

    def _on_search_changed(self, _text: str) -> None:
        self.populate()

    def populate(self) -> None:
        query = self.search.text().strip()
        rows = self.db.list_bookmarks(query=query or None) if self.db.bookmark_count() else []
        clear_layout(self.list_layout)

        if not rows:
            if query:
                empty = EmptyState("search", "Sin resultados", f"No hay marcadores que coincidan con «{query}».")
            else:
                empty = EmptyState(
                    "star",
                    "Sin marcadores",
                    "Pulsa la estrella de la barra de direcciones para guardar tus páginas favoritas.",
                )
            self.list_layout.addWidget(empty)
            self.list_layout.addStretch(1)
            return

        if not query:
            heading = QLabel(f"{len(rows)} guardado{'s' if len(rows) != 1 else ''}")
            heading.setObjectName("groupHeading")
            heading.setContentsMargins(4, 12, 4, 6)
            self.list_layout.addWidget(heading)
        else:
            self.list_layout.addSpacing(10)

        card = QFrame()
        card.setObjectName("groupCard")
        cv = QVBoxLayout(card)
        cv.setContentsMargins(4, 4, 4, 4)
        cv.setSpacing(0)
        for index, row in enumerate(rows):
            if index:
                cv.addWidget(hline())
            item = BookmarkRow(row)
            item.openRequested.connect(self.openUrl.emit)
            item.removeRequested.connect(self._remove_bookmark)
            cv.addWidget(item)
        self.list_layout.addWidget(card)
        self.list_layout.addStretch(1)

    def _remove_bookmark(self, url: str) -> None:
        self.db.remove_bookmark(url)
        self.populate()
        self.bookmarksChanged.emit()


# =========================================================================== #
# Descargas
# =========================================================================== #

class DownloadRow(QFrame):
    pauseRequested = Signal(object)
    cancelRequested = Signal(object)
    openRequested = Signal(object)
    removeRequested = Signal(object)

    def __init__(self, entry: DownloadEntry, parent: QWidget | None = None):
        super().__init__(parent)
        self.entry = entry

        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 8, 4, 8)
        layout.setSpacing(10)

        icon_label = QLabel()
        icon_label.setObjectName("downloadIcon")
        icon_label.setFixedSize(38, 38)
        icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icons.apply_icon(icon_label, "download", "accent_text", 18)

        middle = QVBoxLayout()
        middle.setContentsMargins(0, 0, 0, 0)
        middle.setSpacing(2)
        self.name_label = ElidedLabel(entry.filename, objectName="listTitle")
        self.status_label = ElidedLabel("", objectName="downloadStatus")
        self.bar = QProgressBar()
        self.bar.setObjectName("downloadBar")
        self.bar.setTextVisible(False)
        self.bar.setFixedHeight(6)
        middle.addWidget(self.name_label)
        middle.addWidget(self.status_label)
        middle.addWidget(self.bar)

        buttons = QHBoxLayout()
        buttons.setContentsMargins(0, 0, 0, 0)
        buttons.setSpacing(2)
        self.pause_btn = icon_button("pause", "text2", 18, 34, "rowButton")
        self.cancel_btn = icon_button("close", "text2", 18, 34, "rowButton", "Cancelar descarga")
        self.open_btn = icon_button("external", "accent_text", 18, 34, "rowButton", "Abrir archivo")
        self.remove_btn = icon_button("trash", "muted", 17, 34, "rowButton", "Quitar de la lista")
        self.pause_btn.clicked.connect(lambda: self.pauseRequested.emit(self.entry))
        self.cancel_btn.clicked.connect(lambda: self.cancelRequested.emit(self.entry))
        self.open_btn.clicked.connect(lambda: self.openRequested.emit(self.entry))
        self.remove_btn.clicked.connect(lambda: self.removeRequested.emit(self.entry))
        buttons.addWidget(self.pause_btn)
        buttons.addWidget(self.cancel_btn)
        buttons.addWidget(self.open_btn)
        buttons.addWidget(self.remove_btn)

        layout.addWidget(icon_label, 0, Qt.AlignmentFlag.AlignTop)
        layout.addLayout(middle, 1)
        layout.addLayout(buttons)

        self.set_entry(entry)

    def set_entry(self, entry: DownloadEntry) -> None:
        self.entry = entry
        self.name_label.setText(entry.filename)
        state = entry.state
        total = max(0, entry.total)
        received = max(0, entry.received)

        if state == "progress":
            if total > 0:
                pct = int(min(100, received * 100 / total))
                self.bar.setRange(0, 100)
                self.bar.setValue(pct)
                self.status_label.setText(f"Descargando… {pct}% · {format_bytes(received)} de {format_bytes(total)}")
            else:
                self.bar.setRange(0, 0)
                self.status_label.setText(f"Descargando… {format_bytes(received)}")
            self.bar.show()
        elif state == "paused":
            if total > 0:
                pct = int(min(100, received * 100 / total))
                self.bar.setRange(0, 100)
                self.bar.setValue(pct)
                self.status_label.setText(f"En pausa · {pct}% · {format_bytes(received)} de {format_bytes(total)}")
            else:
                self.bar.setRange(0, 100)
                self.bar.setValue(0)
                self.status_label.setText(f"En pausa · {format_bytes(received)}")
            self.bar.show()
        else:
            self.bar.hide()
            if state == "completed":
                size = total or received
                self.status_label.setText(f"Completado · {format_bytes(size)}" if size else "Completado")
            elif state == "cancelled":
                self.status_label.setText("Cancelado")
            elif state == "interrupted":
                self.status_label.setText("Interrumpido · vuelve a intentar la descarga desde la página")
            else:
                self.status_label.setText(state)
        set_prop(self.status_label, "state", state)

        active = state in ("progress", "paused")
        self.pause_btn.setVisible(active)
        self.cancel_btn.setVisible(active)
        self.open_btn.setVisible(state == "completed")
        self.remove_btn.setVisible(not active)
        if state == "paused":
            icons.apply_icon(self.pause_btn, "play", "text2", 18)
            self.pause_btn.setToolTip("Reanudar descarga")
        else:
            icons.apply_icon(self.pause_btn, "pause", "text2", 18)
            self.pause_btn.setToolTip("Pausar descarga")


class DownloadsPanel(FullPageOverlay):
    def __init__(self, manager: DownloadManager, parent: QWidget | None = None):
        super().__init__("Descargas", parent)
        self.manager = manager
        self._rows: dict[int, DownloadRow] = {}
        self._row_ids: list[int] = []

        self.folder_btn = text_button("Abrir carpeta")
        self.folder_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.folder_btn.clicked.connect(lambda: self.manager.open_folder())
        self.add_header_action(self.folder_btn)

        self.scroll = QScrollArea()
        self.scroll.setObjectName("panelScroll")
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.viewport().setAutoFillBackground(False)
        self.content = QWidget()
        self.content.setObjectName("panelContent")
        self.content.setAutoFillBackground(False)
        self.list_layout = QVBoxLayout(self.content)
        self.list_layout.setContentsMargins(16, 12, 16, 24)
        self.list_layout.setSpacing(0)
        self.scroll.setWidget(self.content)
        self.body.addWidget(self.scroll, 1)

        self.manager.changed.connect(self._on_manager_changed)

    def _on_manager_changed(self) -> None:
        if self.isVisible():
            self.sync()

    def on_open(self) -> None:
        self._row_ids = []
        self._rows = {}
        clear_layout(self.list_layout)
        self.sync()

    def sync(self) -> None:
        entries = self.manager.entries()
        ids = [e.id for e in entries if e.id is not None]
        if ids != self._row_ids:
            clear_layout(self.list_layout)
            self._rows = {}
            self._row_ids = ids
            if not entries:
                empty = EmptyState("download", "Sin descargas", "Los archivos que descargues aparecerán aquí.")
                self.list_layout.addWidget(empty)
                self.list_layout.addStretch(1)
                return
            card = QFrame()
            card.setObjectName("groupCard")
            cv = QVBoxLayout(card)
            cv.setContentsMargins(4, 4, 4, 4)
            cv.setSpacing(0)
            for index, entry in enumerate(entries):
                if index:
                    cv.addWidget(hline())
                row = DownloadRow(entry)
                row.pauseRequested.connect(self.manager.toggle_pause)
                row.cancelRequested.connect(self.manager.cancel)
                row.openRequested.connect(self.manager.open_file)
                row.removeRequested.connect(self.manager.remove)
                cv.addWidget(row)
                if entry.id is not None:
                    self._rows[entry.id] = row
            self.list_layout.addWidget(card)
            self.list_layout.addStretch(1)
        else:
            for entry in entries:
                if entry.id is not None and entry.id in self._rows:
                    self._rows[entry.id].set_entry(entry)


# =========================================================================== #
# Configuración
# =========================================================================== #

class SettingsPanel(FullPageOverlay):
    searchEngineChanged = Signal(str)
    themeChanged = Signal(str)
    desktopChanged = Signal(bool)
    homepageChanged = Signal(str)
    clearHistoryRequested = Signal()
    clearCacheRequested = Signal()
    securityRequested = Signal()
    appsRequested = Signal()
    commentsRequested = Signal()

    def __init__(self, parent: QWidget | None = None):
        super().__init__("Configuración", parent)
        self._updating = False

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
        self.form.setContentsMargins(16, 4, 16, 28)
        self.form.setSpacing(8)
        self.scroll.setWidget(content)
        self.body.addWidget(self.scroll, 1)

        self._build_form()
        self.form.addStretch(1)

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
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(8)
        return card, layout

    def _build_form(self) -> None:
        # ----------------------------- Búsqueda ---------------------------- #
        self._section("Búsqueda")
        card, layout = self._card()
        layout.setContentsMargins(6, 6, 6, 6)
        self.search_row = SettingChoiceRow(
            "Motor de búsqueda",
            [(key, info["name"]) for key, info in SEARCH_ENGINES.items()],
            "google",
        )
        self.search_row.changed.connect(self._on_engine_changed)
        layout.addWidget(self.search_row)
        self.form.addWidget(card)

        # -------------------------- Página de inicio ----------------------- #
        self._section("Página de inicio")
        card, layout = self._card()
        title = QLabel("Dirección de inicio")
        title.setObjectName("settingTitle")
        hint = QLabel("Escribe «inicio» para usar la página integrada o una dirección web (por ejemplo, https://ejemplo.com).")
        hint.setObjectName("settingHint")
        hint.setWordWrap(True)
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(8)
        self.home_edit = QLineEdit()
        self.home_edit.setObjectName("formInput")
        self.home_edit.setPlaceholderText("inicio o https://…")
        self.home_edit.returnPressed.connect(self._apply_home)
        apply_btn = QPushButton("Aplicar")
        apply_btn.setObjectName("primaryButton")
        apply_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        apply_btn.clicked.connect(self._apply_home)
        row.addWidget(self.home_edit, 1)
        row.addWidget(apply_btn)
        self.home_error = QLabel("")
        self.home_error.setObjectName("settingError")
        self.home_error.setWordWrap(True)
        self.home_error.hide()
        layout.addWidget(title)
        layout.addWidget(hint)
        layout.addLayout(row)
        layout.addWidget(self.home_error)
        row_apps = MenuRow("apps", "Catálogo de apps", chevron=True, icon_role="accent_text")
        row_apps.clicked.connect(self.appsRequested.emit)
        layout.addWidget(row_apps)
        self.form.addWidget(card)

        # ------------------------------ Apariencia ------------------------- #
        self._section("Apariencia")
        card, layout = self._card()
        title = QLabel("Tema")
        title.setObjectName("settingTitle")
        hint = QLabel("«Sistema» sigue automáticamente la configuración de tu dispositivo.")
        hint.setObjectName("settingHint")
        hint.setWordWrap(True)
        self.theme_seg = SegmentedControl([("light", "Claro"), ("dark", "Oscuro"), ("system", "Sistema")])
        self.theme_seg.changed.connect(self._on_theme_changed)
        layout.addWidget(title)
        layout.addWidget(self.theme_seg)
        layout.addWidget(hint)
        self.form.addWidget(card)

        # ----------------------------- Navegación -------------------------- #
        self._section("Navegación")
        card, layout = self._card()
        title = QLabel("Versión de los sitios")
        title.setObjectName("settingTitle")
        hint = QLabel(
            "En modo móvil los sitios reciben la versión táctil. En modo escritorio se carga la versión completa "
            "y se recargan las pestañas abiertas."
        )
        hint.setObjectName("settingHint")
        hint.setWordWrap(True)
        self.site_seg = SegmentedControl([("mobile", "Móvil"), ("desktop", "Escritorio")])
        self.site_seg.changed.connect(self._on_site_changed)
        layout.addWidget(title)
        layout.addWidget(self.site_seg)
        layout.addWidget(hint)
        self.form.addWidget(card)

        # --------------------------- Privacidad y datos ------------------- #
        self._section("Privacidad y datos")
        card, layout = self._card()
        layout.setContentsMargins(6, 8, 6, 8)
        title = QLabel("Datos de navegación")
        title.setObjectName("settingTitle")
        title.setContentsMargins(8, 0, 8, 0)
        hint = QLabel("El historial, las cookies y la caché se guardan solo en este dispositivo.")
        hint.setObjectName("settingHint")
        hint.setWordWrap(True)
        hint.setContentsMargins(8, 0, 8, 4)
        row_security = MenuRow("shield", "Seguridad y permisos", chevron=True, icon_role="success")
        row_security.clicked.connect(self.securityRequested.emit)
        row_history = MenuRow("clock", "Borrar historial", chevron=True, icon_role="text2")
        row_history.clicked.connect(self.clearHistoryRequested.emit)
        row_cache = MenuRow("trash", "Borrar caché y cookies", chevron=True, icon_role="text2")
        row_cache.clicked.connect(self.clearCacheRequested.emit)
        layout.addWidget(title)
        layout.addWidget(hint)
        layout.addWidget(row_security)
        layout.addWidget(row_history)
        layout.addWidget(row_cache)
        self.form.addWidget(card)

        # ------------------------------- Acerca de ------------------------- #
        self._section("Acerca de")
        card, layout = self._card()
        about_row = QHBoxLayout()
        about_row.setContentsMargins(0, 0, 0, 0)
        about_row.setSpacing(12)
        logo = QLabel()
        logo.setFixedSize(46, 46)
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo.setPixmap(icons.logo_pixmap(46))
        about_texts = QVBoxLayout()
        about_texts.setContentsMargins(0, 0, 0, 0)
        about_texts.setSpacing(2)
        name = QLabel("Navegador Móvil")
        name.setObjectName("aboutName")
        version = QLabel(f"Versión {VERSION}")
        version.setObjectName("aboutVersion")
        desc = QLabel("Navegador táctil basado en Qt WebEngine (Chromium).")
        desc.setObjectName("settingHint")
        desc.setWordWrap(True)
        about_texts.addWidget(name)
        about_texts.addWidget(version)
        about_texts.addWidget(desc)
        about_row.addWidget(logo, 0, Qt.AlignmentFlag.AlignTop)
        about_row.addLayout(about_texts, 1)
        layout.addLayout(about_row)
        row_comments = MenuRow("message", "Comentarios y sugerencias", chevron=True, icon_role="accent_text")
        row_comments.clicked.connect(self.commentsRequested.emit)
        layout.addWidget(row_comments)
        contact_hint = QLabel(f"¿Quieres escribirme al privado? Mi correo es {CONTACT_EMAIL}")
        contact_hint.setObjectName("settingHint")
        contact_hint.setWordWrap(True)
        contact_hint.setContentsMargins(12, 0, 12, 2)
        contact_hint.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(contact_hint)
        self.form.addWidget(card)

    # ------------------------------------------------------------------ #
    def set_values(self, settings: dict) -> None:
        self._updating = True
        try:
            engine = settings.get("search_engine", "google")
            if engine not in SEARCH_ENGINES:
                engine = "google"
            self.search_row.set_value(engine)
            homepage = settings.get("homepage", "start")
            self.home_edit.setText("inicio" if homepage == "start" or not homepage else homepage)
            self.home_error.hide()
            self.theme_seg.set_value(settings.get("theme", "system"))
            desktop = settings.get("desktop_sites", "0") == "1"
            self.site_seg.set_value("desktop" if desktop else "mobile")
        finally:
            self._updating = False

    def _on_engine_changed(self, value: str) -> None:
        if not self._updating:
            self.searchEngineChanged.emit(value)

    def _on_theme_changed(self, value: str) -> None:
        if not self._updating:
            self.themeChanged.emit(value)

    def _on_site_changed(self, value: str) -> None:
        if not self._updating:
            self.desktopChanged.emit(value == "desktop")

    def _apply_home(self) -> None:
        parsed = parse_homepage(self.home_edit.text())
        if parsed is None:
            self.home_error.setText("Introduce una dirección válida (por ejemplo, https://ejemplo.com) o «inicio».")
            self.home_error.show()
            return
        self.home_error.hide()
        self.home_edit.setText("inicio" if parsed == "start" else parsed)
        self.homepageChanged.emit(parsed)
