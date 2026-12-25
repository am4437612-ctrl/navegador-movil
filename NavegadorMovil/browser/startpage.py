"""Página de inicio integrada (nueva pestaña): búsqueda, accesos rápidos y recientes."""

from __future__ import annotations

from PySide6.QtCore import QEvent, QSize, Qt, Signal
from PySide6.QtGui import QFont, QFontMetrics, QIcon
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from . import icons
from .config import MAX_RECENT_ON_START, VERSION
from .storage import Database
from .urlutils import (
    friendly_time,
    host_of,
    initial_for,
    pretty_url,
    site_initial,
)
from .widgets import ClickableFrame, ElidedLabel, clear_layout, repolish_tree, set_prop


class RecentRow(ClickableFrame):
    def __init__(self, url: str, title: str, visited_at: float, parent: QWidget | None = None):
        super().__init__(parent, "recentRow")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 7, 8, 7)
        layout.setSpacing(10)

        avatar = QLabel()
        avatar.setFixedSize(38, 38)
        avatar.setPixmap(icons.avatar_pixmap(site_initial(url, title), 38, seed=url))
        avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)

        texts = QVBoxLayout()
        texts.setContentsMargins(0, 0, 0, 0)
        texts.setSpacing(1)
        title_label = ElidedLabel(title or host_of(url), objectName="recentTitle")
        host = host_of(url) or pretty_url(url)
        sub_label = ElidedLabel(f"{host} · {friendly_time(visited_at)}", objectName="recentSub")
        texts.addWidget(title_label)
        texts.addWidget(sub_label)

        chev = QLabel()
        chev.setFixedSize(18, 18)
        icons.apply_icon(chev, "chevron_right", "muted", 18)

        layout.addWidget(avatar)
        layout.addLayout(texts, 1)
        layout.addWidget(chev)

        self.url = url
        self.clicked.connect(lambda: self._open())

    def _open(self) -> None:
        # La señal se propaga a través del padre StartPage.
        parent = self.parentWidget()
        while parent is not None and not isinstance(parent, StartPage):
            parent = parent.parentWidget()
        if parent is not None:
            parent.openUrl.emit(self.url)


class StartPage(QWidget):
    searchRequested = Signal(str)
    openUrl = Signal(str)
    showHistoryRequested = Signal()
    showAppsRequested = Signal()
    showBookmarksRequested = Signal()
    showDownloadsRequested = Signal()
    showSecurityRequested = Signal()
    showCommentsRequested = Signal()

    def __init__(self, db: Database, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("startPage")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.db = db
        self._private = False

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        self.scroll = QScrollArea()
        self.scroll.setObjectName("startScroll")
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.viewport().setAutoFillBackground(False)
        outer.addWidget(self.scroll)

        content = QWidget()
        content.setObjectName("startContent")
        content.setAutoFillBackground(False)
        self.scroll.setWidget(content)
        lay = QVBoxLayout(content)
        lay.setContentsMargins(16, 14, 16, 22)
        lay.setSpacing(0)

        # ----------------------------- Portada ----------------------------- #
        self.hero = QFrame()
        self.hero.setObjectName("heroCard")
        hero = QVBoxLayout(self.hero)
        hero.setContentsMargins(18, 20, 18, 16)
        hero.setSpacing(0)

        logo_wrap = QFrame()
        logo_wrap.setObjectName("heroLogoWrap")
        logo_wrap.setFixedSize(72, 72)
        logo_layout = QHBoxLayout(logo_wrap)
        logo_layout.setContentsMargins(0, 0, 0, 0)
        logo = QLabel()
        logo.setFixedSize(54, 54)
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo.setPixmap(icons.logo_pixmap(54))
        logo_layout.addWidget(logo, 0, Qt.AlignmentFlag.AlignCenter)
        hero.addWidget(logo_wrap, 0, Qt.AlignmentFlag.AlignHCenter)
        hero.addSpacing(10)

        brand = QLabel("Navegador Móvil")
        brand.setObjectName("brandTitle")
        brand.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hero.addWidget(brand)

        self.subtitle = QLabel("Tu navegador, simple y rápido")
        self.subtitle.setObjectName("brandSub")
        self.subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hero.addWidget(self.subtitle)
        hero.addSpacing(16)

        # ----------------------------- Búsqueda ----------------------------- #
        self.search_card = QFrame()
        self.search_card.setObjectName("startSearch")
        self.search_card.setFixedHeight(52)
        sl = QHBoxLayout(self.search_card)
        sl.setContentsMargins(15, 4, 6, 4)
        sl.setSpacing(6)

        search_icon = QLabel()
        search_icon.setFixedSize(22, 22)
        search_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icons.apply_icon(search_icon, "search", "muted", 20, color="#6B7280")

        self.search_edit = QLineEdit()
        self.search_edit.setObjectName("startSearchEdit")
        self.search_edit.setPlaceholderText("Busca o escribe una dirección")
        self.search_edit.setClearButtonEnabled(False)
        self.search_edit.returnPressed.connect(self._submit_search)
        self.search_edit.installEventFilter(self)

        self.go_btn = QPushButton()
        self.go_btn.setObjectName("startGo")
        self.go_btn.setFixedSize(36, 36)
        self.go_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.go_btn.setToolTip("Buscar o ir")
        icons.apply_icon(self.go_btn, "arrow_up", "start_go", 18)
        self.go_btn.clicked.connect(self._submit_search)

        sl.addWidget(search_icon)
        sl.addWidget(self.search_edit, 1)
        sl.addWidget(self.go_btn)
        hero.addWidget(self.search_card)
        hero.addSpacing(12)

        # Indicadores de privacidad dentro de la portada.
        self.chips_row = QHBoxLayout()
        self.chips_row.setContentsMargins(0, 0, 0, 0)
        self.chips_row.setSpacing(6)
        self._hero_chips: list[tuple[QFrame, QLabel, QLabel]] = []
        for _ in range(3):
            chip = QFrame()
            chip.setObjectName("heroChip")
            chip.setProperty("on", "true")
            cl = QHBoxLayout(chip)
            cl.setContentsMargins(8, 5, 9, 5)
            cl.setSpacing(5)
            dot = QLabel("●")
            dot.setObjectName("heroChipDot")
            dot.setAlignment(Qt.AlignmentFlag.AlignCenter)
            label = QLabel("")
            label.setObjectName("heroChipText")
            cl.addWidget(dot)
            cl.addWidget(label)
            self.chips_row.addWidget(chip)
            self._hero_chips.append((chip, dot, label))
        hero.addLayout(self.chips_row)
        lay.addWidget(self.hero)

        # ---------------------- Aviso de modo privado ---------------------- #
        self.note_wrap = QWidget()
        note_lay = QVBoxLayout(self.note_wrap)
        note_lay.setContentsMargins(0, 12, 0, 0)
        note_lay.setSpacing(0)
        note_card = QFrame()
        note_card.setObjectName("noteCard")
        nl = QHBoxLayout(note_card)
        nl.setContentsMargins(14, 12, 14, 12)
        nl.setSpacing(12)
        note_icon = QLabel()
        note_icon.setFixedSize(26, 26)
        note_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icons.apply_icon(note_icon, "incognito", "private_bar_text", 24)
        note_texts = QVBoxLayout()
        note_texts.setContentsMargins(0, 0, 0, 0)
        note_texts.setSpacing(2)
        note_title = QLabel("Navegación privada")
        note_title.setObjectName("noteTitle")
        note_body = QLabel(
            "Esta pestaña no guarda tu historial, cookies ni datos de formularios. "
            "Al cerrarla, se borrará todo."
        )
        note_body.setObjectName("noteText")
        note_body.setWordWrap(True)
        note_texts.addWidget(note_title)
        note_texts.addWidget(note_body)
        nl.addWidget(note_icon, 0, Qt.AlignmentFlag.AlignTop)
        nl.addLayout(note_texts, 1)
        note_lay.addWidget(note_card)
        self.note_wrap.hide()
        lay.addWidget(self.note_wrap)

        # ------------------------- Accesos rápidos ------------------------- #
        quick_row = QHBoxLayout()
        quick_row.setContentsMargins(0, 12, 0, 0)
        quick_row.setSpacing(8)
        quick_actions = (
            ("Historial", "clock", self.showHistoryRequested, "Abrir el historial"),
            ("Marcadores", "bookmark", self.showBookmarksRequested, "Abrir los marcadores"),
            ("Descargas", "download", self.showDownloadsRequested, "Abrir las descargas"),
            ("Seguridad", "shield", self.showSecurityRequested, "Abrir seguridad y permisos"),
            ("Comentarios", "message", self.showCommentsRequested, "Escribir un comentario o sugerencia"),
        )
        for text, icon_name, signal, tip in quick_actions:
            btn = QToolButton()
            btn.setObjectName("quickAction")
            btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setToolTip(tip)
            btn.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            btn.setFixedHeight(66)
            icons.apply_icon(btn, icon_name, "accent_text", 22)
            btn.setText(text)
            btn.clicked.connect(lambda _checked=False, sig=signal: sig.emit())
            quick_row.addWidget(btn)
        lay.addLayout(quick_row)

        # ------------------------- Mis apps (tarjeta) ---------------------- #
        apps_card = QFrame()
        apps_card.setObjectName("homeCard")
        ac = QVBoxLayout(apps_card)
        ac.setContentsMargins(12, 12, 12, 10)
        ac.setSpacing(4)
        shortcuts_head = QHBoxLayout()
        shortcuts_head.setContentsMargins(4, 0, 2, 0)
        shortcuts_head.setSpacing(7)
        shortcuts_title = QLabel("Mis apps")
        shortcuts_title.setObjectName("cardTitle")
        self.apps_count = QLabel("0")
        self.apps_count.setObjectName("countBadge")
        self.apps_count.setToolTip("Apps fijadas en Mis apps")
        see_apps = QPushButton("Más apps")
        see_apps.setObjectName("linkButton")
        see_apps.setCursor(Qt.CursorShape.PointingHandCursor)
        see_apps.setToolTip("Abrir el catálogo de apps")
        see_apps.clicked.connect(self.showAppsRequested.emit)
        shortcuts_head.addWidget(shortcuts_title)
        shortcuts_head.addWidget(self.apps_count)
        shortcuts_head.addStretch(1)
        shortcuts_head.addWidget(see_apps)
        ac.addLayout(shortcuts_head)
        self.shortcuts_grid = QGridLayout()
        self.shortcuts_grid.setContentsMargins(0, 4, 0, 0)
        self.shortcuts_grid.setHorizontalSpacing(2)
        self.shortcuts_grid.setVerticalSpacing(2)
        for col in range(4):
            self.shortcuts_grid.setColumnStretch(col, 1)
        ac.addLayout(self.shortcuts_grid)
        lay.addSpacing(12)
        lay.addWidget(apps_card)

        # ------------------------------ Recientes -------------------------- #
        self.recent_section = QFrame()
        self.recent_section.setObjectName("homeCard")
        rw = QVBoxLayout(self.recent_section)
        rw.setContentsMargins(12, 12, 12, 8)
        rw.setSpacing(2)
        recent_head = QHBoxLayout()
        recent_head.setContentsMargins(4, 0, 2, 0)
        recent_head.setSpacing(6)
        recent_title = QLabel("Recientes")
        recent_title.setObjectName("cardTitle")
        see_all = QPushButton("Ver todo")
        see_all.setObjectName("linkButton")
        see_all.setCursor(Qt.CursorShape.PointingHandCursor)
        see_all.clicked.connect(self.showHistoryRequested.emit)
        recent_head.addWidget(recent_title)
        recent_head.addStretch(1)
        recent_head.addWidget(see_all)
        rw.addLayout(recent_head)
        self.recent_box = QVBoxLayout()
        self.recent_box.setContentsMargins(0, 4, 0, 0)
        self.recent_box.setSpacing(0)
        rw.addLayout(self.recent_box)
        lay.addSpacing(12)
        lay.addWidget(self.recent_section)

        lay.addStretch(1)
        lay.addSpacing(10)
        self.contact_link = QPushButton("¿Sugerencias? Escríbeme al privado")
        self.contact_link.setObjectName("linkButton")
        self.contact_link.setCursor(Qt.CursorShape.PointingHandCursor)
        self.contact_link.setToolTip("Abre el apartado de comentarios: escribe tu mensaje y envíalo por correo")
        self.contact_link.clicked.connect(self.showCommentsRequested.emit)
        lay.addWidget(self.contact_link, 0, Qt.AlignmentFlag.AlignHCenter)
        lay.addSpacing(4)
        footer = QLabel(f"Navegador Móvil {VERSION} · Qt WebEngine")
        footer.setObjectName("startFooter")
        footer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(footer)

        self.refresh(False)

    # ------------------------------------------------------------------ #
    def eventFilter(self, obj, event) -> bool:  # noqa: N802
        if obj is self.search_edit:
            if event.type() == QEvent.Type.FocusIn:
                set_prop(self.search_card, "focused", "true")
            elif event.type() == QEvent.Type.FocusOut:
                set_prop(self.search_card, "focused", "false")
        return super().eventFilter(obj, event)

    def _submit_search(self) -> None:
        text = self.search_edit.text().strip()
        if not text:
            self.search_edit.setFocus()
            return
        self.search_edit.clear()
        self.searchRequested.emit(text)

    def _shortcut_clicked(self, url: str) -> None:
        self.openUrl.emit(url)

    def _open_apps(self) -> None:
        self.showAppsRequested.emit()

    def focus_search(self) -> None:
        self.search_edit.setFocus()
        self.search_edit.selectAll()

    # ------------------------------------------------------------------ #
    def _build_shortcuts(self, private: bool) -> None:
        clear_layout(self.shortcuts_grid)
        items: list[tuple[str, str, QIcon]] = []
        seen_hosts: set[str] = set()
        pinned_count = 0
        for app in self.db.pinned_apps():
            pinned_count += 1
            url = str(app["url"])
            icon = QIcon(
                icons.tile_pixmap(
                    52, str(app.get("color") or "#3566F0"), str(app.get("glyph") or "?")
                )
            )
            items.append((str(app["name"]), url, icon))
            host = host_of(url)
            if host:
                seen_hosts.add(host)

        if not private:
            # Sitios visitados que no estén ya entre Mis apps (máximo 4).
            added = 0
            for row in self.db.top_sites(10):
                url = row["url"]
                host = host_of(url)
                if not host or host in seen_hosts:
                    continue
                icon = QIcon(icons.avatar_pixmap(site_initial(url, row.get("title", "")), 52, seed=url))
                items.append((host, url, icon))
                seen_hosts.add(host)
                added += 1
                if added >= 4:
                    break

        if not items:
            # Sin apps fijadas ni historial: invita a abrir el catálogo.
            items.append(("Añadir apps", "", QIcon(icons.tile_pixmap(52, "#3566F0", "+"))))
        self.apps_count.setText(str(pinned_count))

        f = QFont(self.font())
        f.setPixelSize(11)
        fm = QFontMetrics(f)
        for index, (label, url, icon) in enumerate(items):
            btn = QToolButton()
            btn.setObjectName("shortcutTile")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
            btn.setIcon(icon)
            btn.setIconSize(QSize(52, 52))
            btn.setText(fm.elidedText(label, Qt.TextElideMode.ElideRight, 78))
            btn.setToolTip(f"{label}\n{pretty_url(url)}" if url else label)
            btn.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            btn.setFixedHeight(88)
            if url:
                btn.clicked.connect(lambda _checked=False, u=url: self._shortcut_clicked(u))
            else:
                btn.clicked.connect(lambda _checked=False: self._open_apps())
            self.shortcuts_grid.addWidget(btn, index // 4, index % 4)

    def _build_recents(self) -> None:
        clear_layout(self.recent_box)
        rows = self.db.recent_unique(MAX_RECENT_ON_START)
        for row in rows:
            self.recent_box.addWidget(RecentRow(row["url"], row.get("title") or "", row["visited_at"]))

    def _update_hero_chips(self, private: bool) -> None:
        """Muestra el estado real de privacidad o los rasgos del modo privado."""
        if private:
            chips = [
                ("Sin historial", True, "Las pestañas privadas no guardan historial"),
                ("Cookies", True, "Las cookies se borran al cerrar la pestaña privada"),
                ("Al cerrar", True, "Los datos de la pestaña se eliminan al cerrarla"),
            ]
        else:
            settings = self.db.all_settings()
            chips = [
                ("Rastreadores", settings.get("block_trackers", "1") == "1",
                 "Bloqueo de rastreadores y anuncios: activado" if settings.get("block_trackers", "1") == "1"
                 else "Bloqueo de rastreadores y anuncios: desactivado"),
                ("HTTPS", settings.get("https_only", "1") == "1",
                 "HTTPS obligatorio: activado" if settings.get("https_only", "1") == "1"
                 else "HTTPS obligatorio: desactivado"),
                ("DNT/GPC", settings.get("send_dnt", "1") == "1",
                 "Señales Do Not Track y Global Privacy Control: activadas"
                 if settings.get("send_dnt", "1") == "1"
                 else "Señales Do Not Track y Global Privacy Control: desactivadas"),
            ]
        for (chip, dot, label), (text, active, tip) in zip(self._hero_chips, chips):
            label.setText(text)
            dot.setToolTip(tip)
            chip.setToolTip(tip)
            value = "true" if active else "false"
            if chip.property("on") != value:
                chip.setProperty("on", value)
                repolish_tree(chip)

    def refresh(self, private: bool = False) -> None:
        self._private = bool(private)
        if self.property("private") != self._private:
            self.setProperty("private", self._private)
            repolish_tree(self)
        self._update_hero_chips(self._private)
        if self._private:
            self.subtitle.setText("Navegación privada")
            self.search_edit.setPlaceholderText("Busca o escribe una dirección")
            self.note_wrap.show()
            self.recent_section.hide()
        else:
            self.subtitle.setText("Tu navegador, simple y rápido")
            self.search_edit.setPlaceholderText("Busca o escribe una dirección")
            self.note_wrap.hide()
            self._build_recents()
            self.recent_section.setVisible(self.recent_box.count() > 0)
        self._build_shortcuts(self._private)
        icons.refresh_icons(self)
