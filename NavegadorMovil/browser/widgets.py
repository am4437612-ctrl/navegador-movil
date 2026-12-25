"""Componentes reutilizables: botones, etiquetas elididas, interruptores, avisos…"""

from __future__ import annotations

from typing import Callable, Iterable

from PySide6.QtCore import (
    QEasingCurve,
    QEvent,
    QPoint,
    QPropertyAnimation,
    QRectF,
    QSize,
    Qt,
    QTimer,
    Signal,
)
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (
    QAbstractButton,
    QButtonGroup,
    QFrame,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QLayout,
    QMenu,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from . import icons, theme


# --------------------------------------------------------------------------- #
# Utilidades
# --------------------------------------------------------------------------- #

def set_prop(widget: QWidget, name: str, value) -> None:
    """Cambia una propiedad dinámica y vuelve a aplicar el estilo si cambió."""
    if widget.property(name) == value:
        return
    widget.setProperty(name, value)
    repolish(widget)


def repolish(widget: QWidget) -> None:
    style = widget.style()
    if style is not None:
        style.unpolish(widget)
        style.polish(widget)
    widget.update()


def repolish_tree(widget: QWidget) -> None:
    """Vuelve a aplicar el estilo a un widget y a todos sus descendientes."""
    repolish(widget)
    for child in widget.findChildren(QWidget):
        repolish(child)


def clear_layout(layout: QLayout) -> None:
    """Elimina y destruye todos los elementos de un layout."""
    while layout.count():
        item = layout.takeAt(0)
        w = item.widget()
        if w is not None:
            w.hide()
            w.setParent(None)
            w.deleteLater()
        else:
            sub = item.layout()
            if sub is not None:
                clear_layout(sub)
                sub.deleteLater()


def icon_button(
    icon_name: str,
    role: str = "nav",
    icon_size: int = 22,
    button_size: int = 44,
    object_name: str = "navButton",
    tooltip: str = "",
) -> QToolButton:
    btn = QToolButton()
    btn.setObjectName(object_name)
    btn.setFixedSize(button_size, button_size)
    btn.setCursor(Qt.CursorShape.PointingHandCursor)
    btn.setToolTip(tooltip)
    icons.apply_icon(btn, icon_name, role, icon_size)
    return btn


def text_button(text: str, danger: bool = False, object_name: str = "textButton") -> QPushButton:
    btn = QPushButton(text)
    btn.setObjectName(object_name)
    btn.setCursor(Qt.CursorShape.PointingHandCursor)
    if danger:
        btn.setProperty("danger", "true")
    return btn


def hline() -> QFrame:
    line = QFrame()
    line.setObjectName("rowSeparator")
    line.setFixedHeight(1)
    return line


# --------------------------------------------------------------------------- #
# Marco pulsable
# --------------------------------------------------------------------------- #

class ClickableFrame(QFrame):
    clicked = Signal()

    def __init__(self, parent: QWidget | None = None, object_name: str = "clickable"):
        super().__init__(parent)
        self.setObjectName(object_name)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._pressed = False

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
                self.clicked.emit()
                event.accept()
                return
        super().mouseReleaseEvent(event)


# --------------------------------------------------------------------------- #
# Etiqueta con texto elidido (…)
# --------------------------------------------------------------------------- #

class ElidedLabel(QLabel):
    def __init__(
        self,
        text: str = "",
        parent: QWidget | None = None,
        objectName: str | None = None,  # noqa: N803
        mode=Qt.TextElideMode.ElideRight,
    ):
        super().__init__(parent)
        if objectName:
            self.setObjectName(objectName)
        self._full = ""
        self._mode = mode
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.setMinimumWidth(0)
        self.setText(text)

    def setText(self, text: str) -> None:  # noqa: N802
        self._full = text or ""
        super().setText(self._full)
        self.setToolTip(self._full)
        self.update()

    def text(self) -> str:  # noqa: N802
        return self._full

    def fullText(self) -> str:
        return self._full

    def minimumSizeHint(self) -> QSize:  # noqa: N802
        base = super().minimumSizeHint()
        return QSize(0, base.height())

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setPen(self.palette().color(self.foregroundRole()))
        painter.setFont(self.font())
        fm = painter.fontMetrics()
        elided = fm.elidedText(self._full, self._mode, max(0, self.width()))
        painter.drawText(
            self.rect(),
            int(self.alignment()) | int(Qt.AlignmentFlag.AlignVCenter),
            elided,
        )
        painter.end()


# --------------------------------------------------------------------------- #
# Interruptor deslizante
# --------------------------------------------------------------------------- #

class Switch(QAbstractButton):
    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setCheckable(True)
        self.setFixedSize(48, 28)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)

    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(48, 28)

    def paintEvent(self, event) -> None:  # noqa: N802
        c = theme.colors()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        if not self.isEnabled():
            p.setOpacity(0.45)
        track = QRectF(2, 3, self.width() - 4, self.height() - 6)
        radius = track.height() / 2
        if self.isChecked():
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(c["accent"]))
            p.drawRoundedRect(track, radius, radius)
            knob_x = track.right() - radius - 1
        else:
            p.setPen(QPen(QColor(c["border"]), 1))
            p.setBrush(QColor(c["surface3"]))
            p.drawRoundedRect(track, radius, radius)
            knob_x = track.left() + radius + 1
        knob_r = radius - 3
        cy = track.center().y()
        p.setPen(QPen(QColor(0, 0, 0, 28), 1))
        p.setBrush(QColor("#FFFFFF"))
        p.drawEllipse(QRectF(knob_x - knob_r, cy - knob_r, knob_r * 2, knob_r * 2))
        p.end()


# --------------------------------------------------------------------------- #
# Control segmentado (píldoras exclusivas)
# --------------------------------------------------------------------------- #

class SegmentedControl(QFrame):
    changed = Signal(str)

    def __init__(self, options: list[tuple[str, str]], parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("segmented")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(3, 3, 3, 3)
        layout.setSpacing(2)
        self._buttons: dict[str, QPushButton] = {}
        self._group = QButtonGroup(self)
        self._group.setExclusive(True)
        self._value = options[0][0] if options else ""
        for value, label in options:
            btn = QPushButton(label)
            btn.setObjectName("segment")
            btn.setCheckable(True)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            btn.setMinimumHeight(32)
            btn.clicked.connect(lambda _checked=False, v=value: self._on_clicked(v))
            self._group.addButton(btn)
            layout.addWidget(btn)
            self._buttons[value] = btn
        if self._value in self._buttons:
            self._buttons[self._value].setChecked(True)

    def value(self) -> str:
        return self._value

    def set_value(self, value: str, emit: bool = False) -> None:
        if value not in self._buttons:
            return
        changed = value != self._value
        self._value = value
        self._buttons[value].setChecked(True)
        if emit and changed:
            self.changed.emit(value)

    def _on_clicked(self, value: str) -> None:
        if value != self._value:
            self._value = value
            self.changed.emit(value)

    def setEnabled(self, enabled: bool) -> None:  # noqa: N802
        super().setEnabled(enabled)
        for btn in self._buttons.values():
            btn.setEnabled(enabled)


# --------------------------------------------------------------------------- #
# Fila de ajuste que abre un menú de opciones
# --------------------------------------------------------------------------- #

class SettingChoiceRow(ClickableFrame):
    changed = Signal(str)

    def __init__(
        self,
        title: str,
        options: Iterable[tuple[str, str]],
        value: str,
        parent: QWidget | None = None,
    ):
        super().__init__(parent, "settingChoice")
        self._options = list(options)
        self._labels = {v: lab for v, lab in self._options}
        self._value = value
        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 12, 12, 12)
        layout.setSpacing(8)
        title_label = QLabel(title)
        title_label.setObjectName("settingTitle")
        self.value_label = QLabel()
        self.value_label.setObjectName("settingValue")
        self.chevron = QLabel()
        self.chevron.setFixedSize(18, 18)
        icons.apply_icon(self.chevron, "chevron_right", "muted", 18)
        layout.addWidget(title_label)
        layout.addStretch(1)
        layout.addWidget(self.value_label)
        layout.addWidget(self.chevron)
        self._update_label()
        self.clicked.connect(self._open_menu)

    def value(self) -> str:
        return self._value

    def set_value(self, value: str) -> None:
        if value in self._labels:
            self._value = value
            self._update_label()

    def set_options(self, options: Iterable[tuple[str, str]]) -> None:
        """Sustituye las opciones del menú; si el valor actual no existe, usa la primera."""
        self._options = list(options)
        self._labels = {v: lab for v, lab in self._options}
        if self._value not in self._labels:
            self._value = self._options[0][0] if self._options else ""
        self._update_label()

    def _update_label(self) -> None:
        self.value_label.setText(self._labels.get(self._value, self._value))

    def _open_menu(self) -> None:
        menu = QMenu(self)
        for value, label in self._options:
            prefix = "✓  " if value == self._value else "      "
            action = menu.addAction(prefix + label)
            action.triggered.connect(lambda _checked=False, v=value: self._choose(v))
        menu.setMinimumWidth(max(180, self.width() - 8))
        menu.exec(self.mapToGlobal(QPoint(0, self.height() - 4)))

    def _choose(self, value: str) -> None:
        if value != self._value:
            self._value = value
            self._update_label()
            self.changed.emit(value)


# --------------------------------------------------------------------------- #
# Fila de ajuste con interruptor (icono + título + explicación + Switch)
# --------------------------------------------------------------------------- #

class ToggleSettingRow(ClickableFrame):
    changed = Signal(bool)

    def __init__(
        self,
        icon_name: str,
        title: str,
        hint: str,
        checked: bool = False,
        parent: QWidget | None = None,
    ):
        super().__init__(parent, "settingToggle")
        self._updating = False
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(12)

        self.icon_label = QLabel()
        self.icon_label.setFixedSize(26, 28)
        self.icon_label.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter)
        icons.apply_icon(self.icon_label, icon_name, "accent_text", 22)

        texts = QVBoxLayout()
        texts.setContentsMargins(0, 0, 0, 0)
        texts.setSpacing(2)
        self.title_label = QLabel(title)
        self.title_label.setObjectName("settingTitle")
        self.title_label.setWordWrap(True)
        self.hint_label = QLabel(hint)
        self.hint_label.setObjectName("settingHint")
        self.hint_label.setWordWrap(True)
        texts.addWidget(self.title_label)
        texts.addWidget(self.hint_label)

        self.switch = Switch()
        self.switch.setChecked(bool(checked))
        self.switch.toggled.connect(self._on_switch)

        layout.addWidget(self.icon_label, 0, Qt.AlignmentFlag.AlignTop)
        layout.addLayout(texts, 1)
        layout.addWidget(self.switch, 0, Qt.AlignmentFlag.AlignVCenter)
        self.clicked.connect(self._toggle)

    def _on_switch(self, checked: bool) -> None:
        if not self._updating:
            self.changed.emit(bool(checked))

    def _toggle(self) -> None:
        self.switch.toggle()

    def isChecked(self) -> bool:  # noqa: N802
        return self.switch.isChecked()

    def setChecked(self, checked: bool) -> None:  # noqa: N802
        if self.switch.isChecked() == bool(checked):
            return
        self._updating = True
        try:
            self.switch.setChecked(bool(checked))
        finally:
            self._updating = False


# --------------------------------------------------------------------------- #
# Fila de menú (icono + título + complemento opcional)
# --------------------------------------------------------------------------- #

class MenuRow(ClickableFrame):
    def __init__(
        self,
        icon_name: str,
        title: str,
        parent: QWidget | None = None,
        trailing: QWidget | None = None,
        chevron: bool = False,
        danger: bool = False,
        icon_role: str = "text2",
        object_name: str = "menuRow",
    ):
        super().__init__(parent, object_name)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(12)
        self.setMinimumHeight(46)
        self.icon_label = QLabel()
        self.icon_label.setFixedSize(24, 24)
        self.icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icons.apply_icon(self.icon_label, icon_name, icon_role, 21)
        self.title_label = QLabel(title)
        self.title_label.setObjectName("menuRowTitle")
        if danger:
            self.title_label.setProperty("danger", "true")
        layout.addWidget(self.icon_label)
        layout.addWidget(self.title_label, 1)
        if trailing is not None:
            layout.addWidget(trailing, 0, Qt.AlignmentFlag.AlignVCenter)
        if chevron:
            chev = QLabel()
            chev.setFixedSize(18, 18)
            icons.apply_icon(chev, "chevron_right", "muted", 18)
            layout.addWidget(chev)
        self._trailing = trailing


# --------------------------------------------------------------------------- #
# Aviso flotante (toast)
# --------------------------------------------------------------------------- #

class Toast(QLabel):
    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("toast")
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.hide()
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._fade_out)
        self._effect = QGraphicsOpacityEffect(self)
        self._effect.setOpacity(0.0)
        self.setGraphicsEffect(self._effect)
        self._anim: QPropertyAnimation | None = None

    def popup(self, text: str, parent_width: int, bottom_y: int, duration: int = 2300, danger: bool = False) -> None:
        if self._anim is not None:
            self._anim.stop()
        self._timer.stop()
        set_prop(self, "danger", "true" if danger else "false")
        self.setWordWrap(False)
        self.setMinimumWidth(0)
        self.setMaximumWidth(16777215)
        self.setText(text)
        self.ensurePolished()
        maxw = max(160, parent_width - 48)
        self.setMaximumWidth(maxw)
        self.adjustSize()
        if self.width() >= maxw - 2:
            self.setWordWrap(True)
            self.setFixedWidth(maxw)
            self.adjustSize()
        self._place(parent_width, bottom_y)
        self._effect.setOpacity(1.0)
        self.show()
        self.raise_()
        self._timer.start(duration)

    def _place(self, parent_width: int, bottom_y: int) -> None:
        x = max(8, (parent_width - self.width()) // 2)
        y = max(8, bottom_y - self.height())
        self.move(x, y)

    def reposition(self, parent_width: int, bottom_y: int) -> None:
        if self.isVisible():
            self._place(parent_width, bottom_y)

    def _fade_out(self) -> None:
        anim = QPropertyAnimation(self._effect, b"opacity", self)
        anim.setDuration(180)
        anim.setStartValue(1.0)
        anim.setEndValue(0.0)
        anim.finished.connect(self.hide)
        anim.start()
        self._anim = anim


# --------------------------------------------------------------------------- #
# Estado vacío para listas
# --------------------------------------------------------------------------- #

class EmptyState(QWidget):
    def __init__(self, icon_name: str, title: str, text: str, parent: QWidget | None = None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 36, 24, 24)
        layout.setSpacing(8)
        layout.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
        icon_label = QLabel()
        icon_label.setObjectName("emptyIcon")
        icon_label.setFixedSize(72, 72)
        icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icons.apply_icon(icon_label, icon_name, "muted", 32)
        self.title_label = QLabel(title)
        self.title_label.setObjectName("emptyTitle")
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.text_label = QLabel(text)
        self.text_label.setObjectName("emptyText")
        self.text_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.text_label.setWordWrap(True)
        self.text_label.setMaximumWidth(300)
        layout.addWidget(icon_label, 0, Qt.AlignmentFlag.AlignHCenter)
        layout.addSpacing(4)
        layout.addWidget(self.title_label, 0, Qt.AlignmentFlag.AlignHCenter)
        layout.addWidget(self.text_label, 0, Qt.AlignmentFlag.AlignHCenter)

    def set_content(self, icon_name: str, title: str, text: str) -> None:
        self.title_label.setText(title)
        self.text_label.setText(text)
        for child in self.findChildren(QLabel):
            if child.objectName() == "emptyIcon":
                icons.apply_icon(child, icon_name, "muted", 32)


# --------------------------------------------------------------------------- #
# Diálogos con textos en español
# --------------------------------------------------------------------------- #

def confirm(
    parent: QWidget | None,
    title: str,
    text: str,
    confirm_text: str,
    cancel_text: str = "Cancelar",
    danger: bool = False,
) -> bool:
    box = QMessageBox(parent)
    box.setWindowTitle(title)
    box.setIcon(QMessageBox.Icon.NoIcon)
    box.setText(text)
    box.setTextFormat(Qt.TextFormat.PlainText)
    ok_btn = box.addButton(confirm_text, QMessageBox.ButtonRole.AcceptRole)
    cancel_btn = box.addButton(cancel_text, QMessageBox.ButtonRole.RejectRole)
    if danger:
        ok_btn.setProperty("danger", "true")
        repolish(ok_btn)
    box.setDefaultButton(cancel_btn)
    box.setEscapeButton(cancel_btn)
    box.exec()
    return box.clickedButton() is ok_btn


def message(parent: QWidget | None, title: str, text: str, button_text: str = "Aceptar") -> None:
    box = QMessageBox(parent)
    box.setWindowTitle(title)
    box.setIcon(QMessageBox.Icon.NoIcon)
    box.setText(text)
    box.setTextFormat(Qt.TextFormat.PlainText)
    ok_btn = box.addButton(button_text, QMessageBox.ButtonRole.AcceptRole)
    box.setDefaultButton(ok_btn)
    box.setEscapeButton(ok_btn)
    box.exec()
