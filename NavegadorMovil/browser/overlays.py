"""Superposiciones: hoja de menú, selector de pestañas y miniaturas."""

from __future__ import annotations

from PySide6.QtCore import (
    QEasingCurve,
    QPoint,
    QPropertyAnimation,
    QRectF,
    QSize,
    Qt,
    Signal,
)
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from . import icons, theme
from .config import VERSION
from .widgets import (
    ClickableFrame,
    ElidedLabel,
    MenuRow,
    Switch,
    clear_layout,
    hline,
    icon_button,
    text_button,
)


# =========================================================================== #
# Hoja de menú (bottom sheet)
# =========================================================================== #

class MenuSheet(QWidget):
    newTab = Signal()
    newPrivateTab = Signal()
    toggleBookmark = Signal()
    openHistory = Signal()
    openBookmarks = Signal()
    openDownloads = Signal()
    openFind = Signal()
    copyLink = Signal()
    toggleDesktop = Signal(bool)
    openSettings = Signal()
    openApps = Signal()
    openSecurity = Signal()
    openComments = Signal()

    def __init__(self, parent: QWidget):
        super().__init__(parent)
        self.setObjectName("menuBackdrop")
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.hide()
        self._anim: QPropertyAnimation | None = None
        self._preferred = 420
        self._context: dict = {}

        self.sheet = QFrame(self)
        self.sheet.setObjectName("sheet")
        sl = QVBoxLayout(self.sheet)
        sl.setContentsMargins(0, 0, 0, 0)
        sl.setSpacing(0)

        handle_wrap = QWidget()
        hl = QHBoxLayout(handle_wrap)
        hl.setContentsMargins(0, 10, 0, 4)
        hl.setSpacing(0)
        handle = QWidget()
        handle.setObjectName("sheetHandle")
        handle.setFixedSize(40, 4)
        hl.addStretch(1)
        hl.addWidget(handle)
        hl.addStretch(1)
        sl.addWidget(handle_wrap)

        self.scroll = QScrollArea()
        self.scroll.setObjectName("menuScroll")
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.viewport().setAutoFillBackground(False)
        self.rows_host = QWidget()
        self.rows_host.setObjectName("menuRows")
        self.rows_layout = QVBoxLayout(self.rows_host)
        self.rows_layout.setContentsMargins(8, 0, 8, 4)
        self.rows_layout.setSpacing(0)
        self.scroll.setWidget(self.rows_host)
        sl.addWidget(self.scroll, 1)

        self.footer = QLabel(f"Navegador Móvil {VERSION}")
        self.footer.setObjectName("menuFooter")
        self.footer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        fl = QVBoxLayout()
        fl.setContentsMargins(0, 6, 0, 12)
        fl.addWidget(self.footer)
        sl.addLayout(fl)

    # ------------------------------------------------------------------ #
    def paintEvent(self, event) -> None:  # noqa: N802
        p = QPainter(self)
        alpha = 115 if theme.active_theme() == "light" else 150
        p.fillRect(self.rect(), QColor(8, 12, 24, alpha))
        p.end()

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            pos = event.position().toPoint()
            if not self.sheet.geometry().contains(pos):
                self.dismiss()
                event.accept()
                return
        super().mouseReleaseEvent(event)

    # ------------------------------------------------------------------ #
    def _add_section(self, text: str) -> None:
        label = QLabel(text.upper())
        label.setObjectName("menuSection")
        self.rows_layout.addWidget(label)

    def _add_row(
        self,
        icon_name: str,
        title: str,
        callback,
        icon_role: str = "text2",
        trailing: QWidget | None = None,
        chevron: bool = False,
    ) -> MenuRow:
        row = MenuRow(icon_name, title, trailing=trailing, chevron=chevron, icon_role=icon_role)
        row.clicked.connect(callback)
        self.rows_layout.addWidget(row)
        return row

    def _sep(self) -> None:
        self.rows_layout.addSpacing(5)
        self.rows_layout.addWidget(hline())
        self.rows_layout.addSpacing(5)

    def _act(self, signal) -> None:
        self.dismiss()
        signal.emit()

    def _rebuild(self, context: dict) -> None:
        self._context = context
        clear_layout(self.rows_layout)

        self._add_section("Pestaña")
        self._add_row("plus", "Nueva pestaña", lambda: self._act(self.newTab))
        self._add_row(
            "incognito", "Nueva pestaña privada", lambda: self._act(self.newPrivateTab), icon_role="private"
        )
        self._add_row("clock", "Historial", lambda: self._act(self.openHistory))
        self._add_row("bookmark", "Marcadores", lambda: self._act(self.openBookmarks))
        self._add_row("download", "Descargas", lambda: self._act(self.openDownloads))
        self._sep()

        if context.get("can_bookmark"):
            bookmarked = bool(context.get("bookmarked"))
            self._add_row(
                "star_fill" if bookmarked else "star",
                "Quitar de marcadores" if bookmarked else "Añadir a marcadores",
                lambda: self._act(self.toggleBookmark),
                icon_role="amber",
            )

        if context.get("can_search"):
            self._add_section("Página")
            self._add_row("search", "Buscar en la página", lambda: self._act(self.openFind))
            if context.get("can_copy"):
                self._add_row("link", "Copiar enlace", lambda: self._act(self.copyLink))

        self._add_section("Herramientas")
        self._add_row("apps", "Apps", lambda: self._act(self.openApps), icon_role="accent_text")
        self._add_row(
            "shield", "Seguridad y permisos", lambda: self._act(self.openSecurity), icon_role="success"
        )
        self._add_row(
            "message", "Comentarios y sugerencias", lambda: self._act(self.openComments), icon_role="accent_text"
        )

        self._add_section("Vista")
        switch = Switch()
        switch.setChecked(bool(context.get("desktop")))
        switch.toggled.connect(self._desktop_toggled)
        row = self._add_row("desktop", "Sitio de escritorio", switch.toggle, trailing=switch)
        row.setToolTip("Cambia entre la versión móvil y la de escritorio de los sitios web")

        self._sep()
        self._add_row("settings", "Configuración", lambda: self._act(self.openSettings))

    def _desktop_toggled(self, checked: bool) -> None:
        self.toggleDesktop.emit(bool(checked))
        self.dismiss()

    # ------------------------------------------------------------------ #
    def _compute_preferred(self) -> int:
        self.rows_layout.activate()
        rows_h = max(self.rows_layout.sizeHint().height(), self.rows_host.sizeHint().height())
        footer_h = self.footer.sizeHint().height() + 18
        return int(rows_h + 18 + footer_h + 14)

    def _position_sheet(self) -> None:
        w = self.width()
        h = self.height()
        sheet_h = max(220, min(h - 28, self._preferred))
        self.sheet.setGeometry(0, h - sheet_h, w, sheet_h)

    def open_menu(self, context: dict) -> None:
        if self._anim is not None:
            self._anim.stop()
        self._rebuild(context)
        self.setGeometry(self.parentWidget().rect())
        self._preferred = self._compute_preferred()
        self.show()
        self.raise_()
        self._position_sheet()
        self.setFocus(Qt.FocusReason.OtherFocusReason)
        end_pos = self.sheet.pos()
        anim = QPropertyAnimation(self.sheet, b"pos", self)
        anim.setDuration(210)
        anim.setStartValue(QPoint(0, self.height()))
        anim.setEndValue(end_pos)
        anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        anim.start()
        self._anim = anim

    def dismiss(self) -> None:
        if self._anim is not None:
            self._anim.stop()
        self.hide()

    def reposition(self) -> None:
        if not self.isVisible():
            return
        if self._anim is not None:
            self._anim.stop()
        self.setGeometry(self.parentWidget().rect())
        self._position_sheet()


# =========================================================================== #
# Selector de pestañas
# =========================================================================== #

class _Preview(QWidget):
    """Miniatura degradada con la inicial del sitio."""

    def __init__(self, seed: str, glyph: str, parent: QWidget | None = None):
        super().__init__(parent)
        self._seed = seed
        self._glyph = glyph
        self.setFixedHeight(56)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

    def paintEvent(self, event) -> None:  # noqa: N802
        if self.width() <= 0:
            return
        p = QPainter(self)
        pm = icons.preview_pixmap(self.width(), self.height(), self._seed, self._glyph)
        p.drawPixmap(0, 0, pm)
        p.end()


class TabCard(QFrame):
    selected = Signal(object)
    closeRequested = Signal(object)

    def __init__(self, info: dict, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("tabCard")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.tab = info["tab"]
        self._pressed = False
        self.setProperty("active", "true" if info.get("active") else "false")
        self.setProperty("private", "true" if info.get("private") else "false")

        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 8, 8, 10)
        lay.setSpacing(3)

        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 0)
        top.setSpacing(6)
        avatar = QLabel()
        avatar.setFixedSize(22, 22)
        avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        avatar.setPixmap(icons.avatar_pixmap(info.get("initial") or "•", 22, seed=info.get("url") or info.get("title")))
        title = ElidedLabel(info.get("title") or "Nueva pestaña", objectName="tabCardTitle")
        close_btn = icon_button("close", "muted", 16, 28, "rowButton", "Cerrar pestaña")
        close_btn.clicked.connect(lambda: self.closeRequested.emit(self.tab))
        top.addWidget(avatar)
        top.addWidget(title, 1)
        top.addWidget(close_btn)
        lay.addLayout(top)

        host_row = QHBoxLayout()
        host_row.setContentsMargins(0, 0, 0, 2)
        host_row.setSpacing(5)
        if info.get("private"):
            lock = QLabel()
            lock.setFixedSize(16, 16)
            lock.setAlignment(Qt.AlignmentFlag.AlignCenter)
            icons.apply_icon(lock, "incognito", "private", 14)
            host_row.addWidget(lock)
        host = ElidedLabel(info.get("host") or "Página de inicio", objectName="tabCardHost")
        host_row.addWidget(host, 1)
        lay.addLayout(host_row)

        preview = _Preview(info.get("url") or info.get("title") or "?", info.get("initial") or "•")
        lay.addWidget(preview)

        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self._pressed = True
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            was = self._pressed
            self._pressed = False
            if was and self.rect().contains(event.position().toPoint()):
                self.selected.emit(self.tab)
                event.accept()
                return
        super().mouseReleaseEvent(event)


class TabsOverlay(QWidget):
    tabSelected = Signal(object)
    tabClosed = Signal(object)
    newTab = Signal()
    newPrivateTab = Signal()
    closeAll = Signal()
    dismissed = Signal()

    def __init__(self, parent: QWidget):
        super().__init__(parent)
        self.setObjectName("tabsOverlay")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.hide()
        self._cards: list[TabCard] = []

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        header = QWidget()
        hl = QHBoxLayout(header)
        hl.setContentsMargins(18, 16, 10, 8)
        hl.setSpacing(4)
        title = QLabel("Pestañas")
        title.setObjectName("overlayTitle")
        self.close_all_btn = text_button("Cerrar todas", danger=True)
        self.close_all_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.close_all_btn.clicked.connect(self.closeAll.emit)
        done_btn = icon_button("check", "nav", 22, 44, "navButton", "Listo")
        done_btn.clicked.connect(self.dismissed.emit)
        hl.addWidget(title)
        hl.addStretch(1)
        hl.addWidget(self.close_all_btn)
        hl.addWidget(done_btn)
        lay.addWidget(header)

        self.scroll = QScrollArea()
        self.scroll.setObjectName("tabsScroll")
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.viewport().setAutoFillBackground(False)
        self.grid_host = QWidget()
        self.grid_host.setObjectName("tabsGrid")
        self.grid = QGridLayout(self.grid_host)
        self.grid.setContentsMargins(16, 8, 16, 20)
        self.grid.setHorizontalSpacing(12)
        self.grid.setVerticalSpacing(12)
        self.grid.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.grid.setColumnStretch(0, 1)
        self.grid.setColumnStretch(1, 1)
        self.scroll.setWidget(self.grid_host)
        lay.addWidget(self.scroll, 1)

        bottom = QWidget()
        bl = QHBoxLayout(bottom)
        bl.setContentsMargins(16, 10, 16, 18)
        bl.setSpacing(10)
        self.new_btn = QPushButton("Nueva pestaña")
        self.new_btn.setObjectName("primaryButton")
        self.new_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.new_btn.setMinimumHeight(46)
        self.new_btn.setIconSize(QSize(18, 18))
        icons.apply_icon(self.new_btn, "plus", "on_accent", 18)
        self.new_btn.clicked.connect(self.newTab.emit)
        self.private_btn = QPushButton("Privada")
        self.private_btn.setObjectName("privateButton")
        self.private_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.private_btn.setMinimumHeight(46)
        self.private_btn.setIconSize(QSize(18, 18))
        icons.apply_icon(self.private_btn, "incognito", "private_accent", 18)
        self.private_btn.clicked.connect(self.newPrivateTab.emit)
        bl.addWidget(self.new_btn, 1)
        bl.addWidget(self.private_btn, 1)
        lay.addWidget(bottom)

    def refresh(self, tabs: list[dict]) -> None:
        clear_layout(self.grid)
        self._cards = []
        self.close_all_btn.setVisible(len(tabs) > 1)
        for index, info in enumerate(tabs):
            card = TabCard(info)
            card.selected.connect(self.tabSelected.emit)
            card.closeRequested.connect(self.tabClosed.emit)
            self.grid.addWidget(card, index // 2, index % 2)
            self._cards.append(card)

    def open_overlay(self, tabs: list[dict]) -> None:
        self.setGeometry(self.parentWidget().rect())
        self.refresh(tabs)
        self.show()
        self.raise_()
        self.setFocus(Qt.FocusReason.OtherFocusReason)
        icons.refresh_icons(self)
        self.scroll.verticalScrollBar().setValue(0)

    def dismiss(self) -> None:
        self.hide()
