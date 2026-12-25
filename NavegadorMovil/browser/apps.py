"""Panel «Apps»: catálogo de apps web, fijar/quitar de Mis apps y añadir apps propias."""

from __future__ import annotations

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from . import icons
from .config import CUSTOM_APP_CATEGORY
from .panels import FullPageOverlay, SearchBar
from .storage import Database
from .urlutils import gradient_for, host_of, normalize_url_only, pretty_url
from .widgets import (
    ClickableFrame,
    ElidedLabel,
    EmptyState,
    SettingChoiceRow,
    clear_layout,
    confirm,
    hline,
    icon_button,
    text_button,
)


class AppRow(ClickableFrame):
    """Fila del catálogo: icono, nombre, categoría y botones de fijar/eliminar."""

    openRequested = Signal(str)
    pinToggled = Signal(str)
    deleteRequested = Signal(str)

    def __init__(self, app: dict, parent: QWidget | None = None):
        super().__init__(parent, "listRow")
        url = str(app["url"])
        pinned = bool(app.get("pinned"))
        custom = bool(app.get("is_custom"))

        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 8, 4, 8)
        layout.setSpacing(10)

        icon_label = QLabel()
        icon_label.setFixedSize(38, 38)
        icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_label.setPixmap(
            icons.tile_pixmap(38, str(app.get("color") or "#3566F0"), str(app.get("glyph") or "?"))
        )

        texts = QVBoxLayout()
        texts.setContentsMargins(0, 0, 0, 0)
        texts.setSpacing(1)
        category = str(app.get("category") or "App")
        if category == CUSTOM_APP_CATEGORY:
            category = "Personalizada"
        sub_text = f"{category} · {host_of(url) or pretty_url(url)}"
        texts.addWidget(ElidedLabel(str(app.get("name") or url), objectName="listTitle"))
        texts.addWidget(ElidedLabel(sub_text, objectName="listSub"))

        buttons = QHBoxLayout()
        buttons.setContentsMargins(0, 0, 0, 0)
        buttons.setSpacing(2)
        pin_btn = icon_button(
            "check" if pinned else "plus",
            "success" if pinned else "muted",
            17,
            34,
            "rowButton",
            "Quitar de Mis apps" if pinned else "Añadir a Mis apps",
        )
        pin_btn.clicked.connect(lambda: self.pinToggled.emit(url))
        buttons.addWidget(pin_btn)
        if custom:
            del_btn = icon_button("trash", "muted", 16, 34, "rowButton", "Eliminar app personalizada")
            del_btn.clicked.connect(lambda: self.deleteRequested.emit(url))
            buttons.addWidget(del_btn)

        layout.addWidget(icon_label)
        layout.addLayout(texts, 1)
        layout.addLayout(buttons)

        self.clicked.connect(lambda: self.openRequested.emit(url))


class AppsPanel(FullPageOverlay):
    """Catálogo completo de apps con búsqueda, categorías y apps personalizadas."""

    openUrl = Signal(str)
    appsChanged = Signal()
    notified = Signal(str)

    def __init__(self, db: Database, parent: QWidget | None = None):
        super().__init__("Apps", parent)
        self.db = db
        self._form_visible = False

        self.add_btn = text_button("Añadir app")
        self.add_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.add_btn.clicked.connect(self._toggle_add_form)
        self.add_header_action(self.add_btn)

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
        self.form.setContentsMargins(16, 10, 16, 24)
        self.form.setSpacing(8)
        self.scroll.setWidget(content)
        self.body.addWidget(self.scroll, 1)

        self._build_add_form()
        self._build_filters()
        self.form.addStretch(1)

    # ------------------------------------------------------------------ #
    # Construcción
    # ------------------------------------------------------------------ #
    def _build_add_form(self) -> None:
        self.add_card = QFrame()
        self.add_card.setObjectName("settingsCard")
        layout = QVBoxLayout(self.add_card)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(6)

        title = QLabel("Añadir app personalizada")
        title.setObjectName("settingTitle")
        hint = QLabel("Escribe un nombre y una dirección web. Se añadirá a Mis apps en la página de inicio.")
        hint.setObjectName("settingHint")
        hint.setWordWrap(True)
        self.app_name_edit = QLineEdit()
        self.app_name_edit.setObjectName("formInput")
        self.app_name_edit.setPlaceholderText("Nombre (ej. Mi correo)")
        self.app_name_edit.returnPressed.connect(lambda: self.app_url_edit.setFocus())
        self.app_url_edit = QLineEdit()
        self.app_url_edit.setObjectName("formInput")
        self.app_url_edit.setPlaceholderText("Dirección (ej. correo.ejemplo.com)")
        self.app_url_edit.returnPressed.connect(self._add_custom)
        self.add_error = QLabel("")
        self.add_error.setObjectName("settingError")
        self.add_error.setWordWrap(True)
        self.add_error.hide()

        buttons = QHBoxLayout()
        buttons.setContentsMargins(0, 2, 0, 0)
        buttons.setSpacing(8)
        buttons.addStretch(1)
        cancel_btn = text_button("Cancelar")
        cancel_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        cancel_btn.clicked.connect(self._toggle_add_form)
        add_btn = QPushButton("Añadir")
        add_btn.setObjectName("primaryButton")
        add_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        add_btn.clicked.connect(self._add_custom)
        buttons.addWidget(cancel_btn)
        buttons.addWidget(add_btn)

        layout.addWidget(title)
        layout.addWidget(hint)
        layout.addWidget(self.app_name_edit)
        layout.addWidget(self.app_url_edit)
        layout.addWidget(self.add_error)
        layout.addLayout(buttons)
        self.add_card.hide()
        self.form.addWidget(self.add_card)

    def _build_filters(self) -> None:
        self.search = SearchBar("Buscar apps")
        self.search.textChanged.connect(self._on_filter_changed)
        self.form.addWidget(self.search)

        card = QFrame()
        card.setObjectName("settingsCard")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(2, 2, 2, 2)
        card_layout.setSpacing(0)
        self.category_row = SettingChoiceRow("Categoría", [("all", "Todas")], "all")
        self.category_row.changed.connect(self._on_category_changed)
        card_layout.addWidget(self.category_row)
        self.form.addWidget(card)

        self.heading = QLabel("")
        self.heading.setObjectName("groupHeading")
        self.heading.setContentsMargins(4, 8, 4, 2)
        self.form.addWidget(self.heading)

        self.list_layout = QVBoxLayout()
        self.list_layout.setContentsMargins(0, 0, 0, 0)
        self.list_layout.setSpacing(0)
        self.form.addLayout(self.list_layout)

    # ------------------------------------------------------------------ #
    # Apertura y filtros
    # ------------------------------------------------------------------ #
    def on_open(self) -> None:
        self._form_visible = False
        self.add_card.hide()
        self.app_name_edit.clear()
        self.app_url_edit.clear()
        self.add_error.hide()
        self.search.clear()
        self._sync_categories()
        self.category_row.set_value("all")
        self.scroll.verticalScrollBar().setValue(0)
        self.populate()

    def _category(self) -> str | None:
        value = self.category_row.value()
        return None if value in ("", "all") else value

    def _sync_categories(self) -> None:
        options: list[tuple[str, str]] = [("all", "Todas")]
        for category in self.db.app_categories():
            label = "Personalizadas" if category == CUSTOM_APP_CATEGORY else category
            options.append((category, label))
        self.category_row.set_options(options)

    def _on_filter_changed(self, _text: str) -> None:
        self.populate()
        self.scroll.verticalScrollBar().setValue(0)

    def _on_category_changed(self, _value: str) -> None:
        self.populate()
        self.scroll.verticalScrollBar().setValue(0)

    def populate(self) -> None:
        query = self.search.text().strip()
        rows = self.db.list_apps(query=query or None, category=self._category())
        pinned = self.db.app_count(only_pinned=True)
        total = len(rows)
        noun = "app" if total == 1 else "apps"
        pinned_txt = "1 en Mis apps" if pinned == 1 else f"{pinned} en Mis apps"
        self.heading.setText(f"{total} {noun} · {pinned_txt}")

        clear_layout(self.list_layout)
        if not rows:
            if query:
                empty = EmptyState(
                    "search",
                    "Sin resultados",
                    f"No hay apps que coincidan con «{query}».",
                )
            else:
                empty = EmptyState(
                    "apps",
                    "Sin apps en esta categoría",
                    "Prueba con otra categoría o añade una app personalizada.",
                )
            self.list_layout.addWidget(empty)
            self.list_layout.addStretch(1)
            return

        card = QFrame()
        card.setObjectName("groupCard")
        cv = QVBoxLayout(card)
        cv.setContentsMargins(4, 4, 4, 4)
        cv.setSpacing(0)
        for index, app in enumerate(rows):
            if index:
                cv.addWidget(hline())
            item = AppRow(app)
            item.openRequested.connect(self.openUrl.emit)
            item.pinToggled.connect(self._toggle_pin)
            item.deleteRequested.connect(self._delete_custom)
            cv.addWidget(item)
        self.list_layout.addWidget(card)
        self.list_layout.addStretch(1)

    # ------------------------------------------------------------------ #
    # Acciones
    # ------------------------------------------------------------------ #
    def _toggle_add_form(self) -> None:
        self._form_visible = not self._form_visible
        self.add_card.setVisible(self._form_visible)
        self.add_error.hide()
        self.add_btn.setText("Cerrar" if self._form_visible else "Añadir app")
        if self._form_visible:
            self.scroll.verticalScrollBar().setValue(0)
            self.app_name_edit.setFocus(Qt.FocusReason.OtherFocusReason)

    def _add_custom(self) -> None:
        name = self.app_name_edit.text().strip()
        if not name:
            self.add_error.setText("Escribe un nombre para la app.")
            self.add_error.show()
            self.app_name_edit.setFocus()
            return
        parsed = normalize_url_only(self.app_url_edit.text())
        if not parsed or not parsed.lower().startswith(("http://", "https://")):
            self.add_error.setText("Introduce una dirección web válida (por ejemplo, ejemplo.com).")
            self.add_error.show()
            self.app_url_edit.setFocus()
            return

        existing = self.db.get_app(parsed)
        if existing is not None:
            self.db.set_app_pinned(parsed, True)
            message = f"«{existing['name']}» ya está en el catálogo: añadida a Mis apps"
        else:
            color = gradient_for(parsed)[0]
            glyph = next((ch.upper() for ch in name if ch.isalnum()), "?")
            created = self.db.add_custom_app(name, parsed, color, glyph)
            message = "App añadida a Mis apps" if created else f"«{name}» añadida a Mis apps"

        self._add_custom_done(message)

    def _add_custom_done(self, message: str) -> None:
        self._form_visible = False
        self.add_card.hide()
        self.add_btn.setText("Añadir app")
        self.app_name_edit.clear()
        self.app_url_edit.clear()
        self.add_error.hide()
        self.search.clear()
        self._sync_categories()
        self.category_row.set_value("all")
        self.populate()
        self.scroll.verticalScrollBar().setValue(0)
        self.appsChanged.emit()
        self.notified.emit(message)

    def _toggle_pin(self, url: str) -> None:
        new_state = self.db.toggle_app_pinned(url)
        if new_state is None:
            return
        self.populate()
        self.appsChanged.emit()
        self.notified.emit("Añadida a Mis apps" if new_state else "Quitada de Mis apps")

    def _delete_custom(self, url: str) -> None:
        app = self.db.get_app(url)
        if app is None or not app.get("is_custom"):
            return
        ok = confirm(
            self.window(),
            "Eliminar app",
            f"¿Quitar «{app['name']}» de tus apps personalizadas?\n\nTambién desaparecerá de Mis apps.",
            "Eliminar",
            danger=True,
        )
        if not ok:
            return
        if not self.db.remove_custom_app(url):
            return
        scroll_value = self.scroll.verticalScrollBar().value()
        self._sync_categories()
        self.populate()
        QTimer.singleShot(0, lambda: self.scroll.verticalScrollBar().setValue(scroll_value))
        self.appsChanged.emit()
        self.notified.emit("App eliminada")
