"""Iconos SVG integrados, avatares y elementos gráficos generados con QPainter."""

from __future__ import annotations

import math
from typing import Any

from PySide6.QtCore import QByteArray, QPointF, QRectF, QSize, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QIcon,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPixmap,
)
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QAbstractButton, QLabel, QWidget

from . import theme
from .urlutils import gradient_for

_SVG_PATHS: dict[str, str] = {
    "globe": '<circle cx="12" cy="12" r="10"/><line x1="2" y1="12" x2="22" y2="12"/>'
             '<path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/>',
    "lock": '<rect x="3" y="11" width="18" height="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
    "reload": '<polyline points="23 4 23 10 17 10"/><polyline points="1 20 1 14 7 14"/>'
              '<path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15"/>',
    "close": '<line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/>',
    "back": '<line x1="19" y1="12" x2="5" y2="12"/><polyline points="12 19 5 12 12 5"/>',
    "forward": '<line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/>',
    "home": '<path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><polyline points="9 22 9 12 15 12 15 22"/>',
    "tabs": '<rect x="9" y="9" width="13" height="13" rx="2" ry="2"/>'
            '<path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>',
    "menu": '<circle cx="12" cy="5" r="1.7" fill="COLOR" stroke="none"/><circle cx="12" cy="12" r="1.7" fill="COLOR" stroke="none"/>'
            '<circle cx="12" cy="19" r="1.7" fill="COLOR" stroke="none"/>',
    "star": '<polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/>',
    "star_fill": '<polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2" fill="COLOR"/>',
    "plus": '<line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/>',
    "clock": '<circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/>',
    "bookmark": '<path d="M19 21l-7-5-7 5V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z"/>',
    "bookmark_fill": '<path d="M19 21l-7-5-7 5V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z" fill="COLOR"/>',
    "download": '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/>'
                '<line x1="12" y1="15" x2="12" y2="3"/>',
    "settings": '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z"/>',
    "incognito": '<path d="M4 15h16"/><path d="M5.5 15l1.75-6.5A2.2 2.2 0 0 1 9.38 7h5.24a2.2 2.2 0 0 1 2.13 1.5L18.5 15"/>'
                 '<circle cx="7.3" cy="17.6" r="2.1"/><circle cx="16.7" cy="17.6" r="2.1"/><path d="M9.4 17.6h5.2"/>',
    "search": '<circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/>',
    "chevron_right": '<polyline points="9 18 15 12 9 6"/>',
    "chevron_left": '<polyline points="15 18 9 12 15 6"/>',
    "chevron_down": '<polyline points="6 9 12 15 18 9"/>',
    "chevron_up": '<polyline points="18 15 12 9 6 15"/>',
    "check": '<polyline points="20 6 9 17 4 12"/>',
    "trash": '<polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/>'
             '<line x1="10" y1="11" x2="10" y2="17"/><line x1="14" y1="11" x2="14" y2="17"/>',
    "play": '<polygon points="6 4 20 12 6 20 6 4" fill="COLOR"/>',
    "pause": '<rect x="6" y="4" width="4" height="16" rx="1" fill="COLOR" stroke="none"/><rect x="14" y="4" width="4" height="16" rx="1" fill="COLOR" stroke="none"/>',
    "folder": '<path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"/>',
    "desktop": '<rect x="2" y="3" width="20" height="14" rx="2" ry="2"/><line x1="8" y1="21" x2="16" y2="21"/><line x1="12" y1="17" x2="12" y2="21"/>',
    "mobile": '<rect x="5" y="2" width="14" height="20" rx="2" ry="2"/><line x1="12" y1="18" x2="12.01" y2="18"/>',
    "link": '<path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/>'
            '<path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/>',
    "info": '<circle cx="12" cy="12" r="10"/><line x1="12" y1="16" x2="12" y2="12"/><line x1="12" y1="8" x2="12.01" y2="8"/>',
    "alert": '<path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/>'
             '<line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/>',
    "compass": '<circle cx="12" cy="12" r="10"/><polygon points="16.24 7.76 14.12 14.12 7.76 16.24 9.88 9.88 16.24 7.76"/>',
    "arrow_up": '<line x1="12" y1="19" x2="12" y2="5"/><polyline points="5 12 12 5 19 12"/>',
    "external": '<path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/><polyline points="15 3 21 3 21 9"/><line x1="10" y1="14" x2="21" y2="3"/>',
    "shield": '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>',
    "apps": '<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/>'
            '<rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>',
    "ban": '<circle cx="12" cy="12" r="10"/><line x1="4.93" y1="4.93" x2="19.07" y2="19.07"/>',
    "key": '<path d="M21 2l-2 2m-7.61 7.61a5.5 5.5 0 1 1-7.778 7.778 5.5 5.5 0 0 1 7.777-7.777zm0 0L15.5 7.5m0 0l3 3L22 7l-3-3m-3.5 3.5L19 4"/>',
    "eye_off": '<path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94'
               'M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19m-6.72-1.07a3 3 0 1 1-4.24-4.24"/>'
               '<line x1="1" y1="1" x2="23" y2="23"/>',
    "message": '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>',
    "mail": '<rect x="2" y="4" width="20" height="16" rx="2"/><path d="M22 6l-10 7L2 6"/>',
    "send": '<line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/>',
    "copy": '<rect x="9" y="9" width="13" height="13" rx="2" ry="2"/>'
            '<path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>',
}

ROLE_ALIASES = {
    "incognito": "incognito",
}


def _svg(name: str, color: str) -> str:
    body = _SVG_PATHS.get(name, _SVG_PATHS["globe"])
    body = body.replace("COLOR", color)
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
        f'stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        f"{body}</svg>"
    )


def _context_private(widget: QWidget) -> bool:
    w: Any = widget
    while w is not None:
        if isinstance(w, QWidget):
            try:
                if w.property("private") is True:
                    return True
            except Exception:
                pass
            w = w.parentWidget()
        else:
            break
    return False


def color_for_role(role: str, widget: Any) -> str:
    c = theme.colors()
    if isinstance(widget, QAbstractButton) and not widget.isEnabled() and role not in ("on_accent", "private_on_accent"):
        return c["muted"]
    private = _context_private(widget) if isinstance(widget, QWidget) else False
    if role == "start_go":
        return c["private_on_accent"] if private else c["on_accent"]
    if role in ("nav", "pill", "bar"):
        if private:
            return c["private_bar_text"]
        # En la barra inferior los iconos en reposo son un poco más suaves.
        return c["text2"]
    return c.get(role, c["text"])


def svg_pixmap(name: str, color: str, size: int) -> QPixmap:
    """Renderiza un icono SVG a 2x para que se vea nítido en pantallas HiDPI."""
    dpr = 2
    px = max(1, int(round(size * dpr)))
    pm = QPixmap(px, px)
    pm.setDevicePixelRatio(dpr)
    pm.fill(Qt.GlobalColor.transparent)
    renderer = QSvgRenderer(QByteArray(_svg(name, color).encode("utf-8")))
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    renderer.render(p, QRectF(0, 0, size, size))
    p.end()
    return pm


def svg_icon(name: str, color: str, size: int = 24) -> QIcon:
    return QIcon(svg_pixmap(name, color, size))


def _apply_stored(widget: Any) -> None:
    name = widget.property("aiName")
    if not name:
        return
    role = widget.property("aiRole") or "text"
    try:
        size = int(widget.property("aiSize") or 22)
    except (TypeError, ValueError):
        size = 22
    override = widget.property("aiColor")
    color = override if override else color_for_role(role, widget)
    pm = svg_pixmap(str(name), color, size)
    if isinstance(widget, QLabel):
        widget.setPixmap(pm)
    elif isinstance(widget, QAbstractButton):
        widget.setIcon(QIcon(pm))
        widget.setIconSize(QSize(size, size))


def apply_icon(widget: Any, name: str, role: str = "text", size: int = 22, color: str | None = None) -> None:
    """Asigna un icono SVG a un QAbstractButton o QLabel y lo registra para refrescos."""
    widget.setProperty("aiName", name)
    widget.setProperty("aiRole", role)
    widget.setProperty("aiSize", int(size))
    widget.setProperty("aiColor", color or "")
    _apply_stored(widget)


def refresh_icons(root: QWidget) -> None:
    """Vuelve a pintar todos los iconos registrados (cambio de tema, estado o color)."""
    if root.property("aiName"):
        _apply_stored(root)
    for child in root.findChildren(QWidget):
        if child.property("aiName"):
            _apply_stored(child)


# --------------------------------------------------------------------------- #
# Avatares, mosaicos y logotipo
# --------------------------------------------------------------------------- #

def _luminance(hex_color: str) -> float:
    qc = QColor(hex_color)
    return (0.2126 * qc.redF() + 0.7152 * qc.greenF() + 0.0722 * qc.blueF())


def draw_glyph(p: QPainter, rect: QRectF, glyph: str, color: QColor) -> None:
    """Dibuja un glifo centrado (con triángulo especial para el play)."""
    p.setPen(color)
    if glyph == "▶":
        cx = rect.center().x()
        cy = rect.center().y()
        w = rect.width() * 0.34
        h = rect.height() * 0.40
        path = QPainterPath()
        path.moveTo(cx - w * 0.42, cy - h * 0.55)
        path.lineTo(cx + w * 0.62, cy)
        path.lineTo(cx - w * 0.42, cy + h * 0.55)
        path.closeSubpath()
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(color)
        p.drawPath(path)
        return
    font = QFont("Segoe UI", 10)
    font.setBold(True)
    n = max(1, len(glyph))
    if n == 1:
        px = int(rect.height() * 0.46)
    elif n == 2:
        px = int(rect.height() * 0.36)
    else:
        px = int(rect.height() * 0.28)
    font.setPixelSize(max(6, px))
    p.setFont(font)
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawText(rect, int(Qt.AlignmentFlag.AlignCenter), glyph)


def tile_pixmap(
    size: int,
    bg: str | tuple[str, str],
    glyph: str = "?",
    fg: str | None = None,
    radius: float = 0.5,
) -> QPixmap:
    """Círculo (o cuadrado redondeado) de color con un glifo, en formato 2x."""
    dpr = 2
    px = int(round(size * dpr))
    pm = QPixmap(px, px)
    pm.setDevicePixelRatio(dpr)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    rect = QRectF(0, 0, size, size)
    r = size * radius
    path = QPainterPath()
    path.addRoundedRect(rect, r, r)
    if isinstance(bg, tuple):
        grad = QLinearGradient(0, 0, size, size)
        grad.setColorAt(0.0, QColor(bg[0]))
        grad.setColorAt(1.0, QColor(bg[1]))
        p.fillPath(path, grad)
        ref = bg[0]
    else:
        base = QColor(bg)
        grad = QLinearGradient(0, 0, size, size)
        grad.setColorAt(0.0, base.lighter(112))
        grad.setColorAt(1.0, base.darker(106))
        p.fillPath(path, grad)
        ref = bg
    if fg is None:
        fg = "#1B1F2A" if _luminance(ref) > 0.62 else "#FFFFFF"
    draw_glyph(p, rect, glyph, QColor(fg))
    p.end()
    return pm


def avatar_pixmap(text: str, size: int = 40, seed: str | None = None) -> QPixmap:
    """Avatar circular con degradado y la inicial del sitio."""
    colors_pair = gradient_for(seed or text)
    glyph = "•"
    for ch in text or "":
        if ch.isalnum():
            glyph = ch.upper()
            break
    return tile_pixmap(size, colors_pair, glyph, fg="#FFFFFF")


def preview_pixmap(width: int, height: int, seed: str, glyph: str) -> QPixmap:
    """Miniatura decorativa para las tarjetas del selector de pestañas."""
    dpr = 2
    pm = QPixmap(max(1, int(width * dpr)), max(1, int(height * dpr)))
    pm.setDevicePixelRatio(dpr)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    rect = QRectF(0, 0, width, height)
    path = QPainterPath()
    path.addRoundedRect(rect, 12, 12)
    c1, c2 = gradient_for(seed)
    grad = QLinearGradient(0, 0, width, height)
    grad.setColorAt(0.0, QColor(c1))
    grad.setColorAt(1.0, QColor(c2))
    p.fillPath(path, grad)
    p.setClipPath(path)
    # Brillo diagonal sutil
    shine = QPainterPath()
    shine.moveTo(width * 0.55, 0)
    shine.lineTo(width * 0.85, 0)
    shine.lineTo(width * 0.55, height)
    shine.lineTo(width * 0.25, height)
    shine.closeSubpath()
    p.fillPath(shine, QColor(255, 255, 255, 22))
    # Letra grande semitransparente
    font = QFont("Segoe UI", 10)
    font.setBold(True)
    font.setPixelSize(max(10, int(height * 0.72)))
    p.setFont(font)
    p.setPen(QColor(255, 255, 255, 205))
    g = "•"
    for ch in glyph or "":
        if ch.isalnum():
            g = ch.upper()
            break
    p.drawText(rect, int(Qt.AlignmentFlag.AlignCenter), g)
    p.end()
    return pm


def logo_pixmap(size: int = 64) -> QPixmap:
    """Logotipo: cuadrado redondeado con degradado y brújula."""
    dpr = 2
    px = int(round(size * dpr))
    pm = QPixmap(px, px)
    pm.setDevicePixelRatio(dpr)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    rect = QRectF(0, 0, size, size)
    radius = size * 0.29
    path = QPainterPath()
    path.addRoundedRect(rect, radius, radius)
    grad = QLinearGradient(0, 0, size, size)
    grad.setColorAt(0.0, QColor("#3566F0"))
    grad.setColorAt(0.55, QColor("#5B5CF5"))
    grad.setColorAt(1.0, QColor("#8B4DFF"))
    p.fillPath(path, grad)
    # Destello superior
    gloss = QPainterPath()
    gloss.addEllipse(QRectF(-size * 0.25, -size * 0.55, size * 1.5, size * 0.95))
    p.setClipPath(path)
    p.fillPath(gloss, QColor(255, 255, 255, 26))
    # Icono de brújula
    icon_size = size * 0.56
    renderer = QSvgRenderer(QByteArray(_svg("compass", "#FFFFFF").encode("utf-8")))
    p.setClipping(False)
    renderer.render(p, QRectF((size - icon_size) / 2, (size - icon_size) / 2, icon_size, icon_size))
    p.end()
    return pm
