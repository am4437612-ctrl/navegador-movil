#!/usr/bin/env python3
"""Genera la imagen de canal, el avatar y la marca de agua para YouTube."""
from __future__ import annotations

import os
import sys
from pathlib import Path

if sys.platform == "win32":
    os.environ.setdefault("QT_QPA_PLATFORM", "windows")

RAIZ = Path(__file__).resolve().parents[2]
SALIDA = RAIZ / "Promocion" / "marca"
SALIDA.mkdir(parents=True, exist_ok=True)
LOGO = RAIZ / "SitioWeb" / "assets" / "logo.svg"
CAPTURA = RAIZ / "NavegadorMovil" / "docs" / "captura_inicio.png"

from PySide6.QtCore import QByteArray, QPointF, QRectF, Qt  # noqa: E402
from PySide6.QtGui import (  # noqa: E402
    QColor,
    QFont,
    QFontMetrics,
    QGuiApplication,
    QImage,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QRadialGradient,
)
from PySide6.QtSvg import QSvgRenderer  # noqa: E402

APP = QGuiApplication.instance() or QGuiApplication([])

COMPAS = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="#FFFFFF" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">'
    '<circle cx="12" cy="12" r="10"/>'
    '<polygon points="16.24 7.76 14.12 14.12 7.76 16.24 9.88 9.88 16.24 7.76" fill="#FFFFFF" fill-opacity=".12"/>'
    "</svg>"
)


def fuente(tam: int, peso=QFont.Weight.DemiBold, espaciado: float = 0.0) -> QFont:
    f = QFont("Segoe UI")
    f.setPixelSize(tam)
    f.setWeight(peso)
    f.setHintingPreference(QFont.HintingPreference.PreferNoHinting)
    if espaciado:
        f.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, espaciado)
    return f


def logo_cuadrado(tam: int) -> QImage:
    img = QImage(tam, tam, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(Qt.GlobalColor.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    r = QRectF(0, 0, tam, tam)
    grad = QLinearGradient(0, 0, tam, tam)
    grad.setColorAt(0.0, QColor("#3566F0"))
    grad.setColorAt(0.55, QColor("#5B5CF5"))
    grad.setColorAt(1.0, QColor("#8B4DFF"))
    p.fillRect(r, grad)
    brillo = QRadialGradient(QPointF(tam * 0.34, tam * 0.1), tam * 0.95)
    brillo.setColorAt(0.0, QColor(255, 255, 255, 78))
    brillo.setColorAt(1.0, QColor(255, 255, 255, 0))
    p.fillRect(r, brillo)
    lado = tam * 0.58
    QSvgRenderer(QByteArray(COMPAS.encode("utf-8"))).render(
        p, QRectF((tam - lado) / 2, (tam - lado) / 2, lado, lado)
    )
    p.end()
    return img


def logo_svg(tam: int) -> QImage:
    img = QImage(tam, tam, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(Qt.GlobalColor.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    QSvgRenderer(QByteArray(LOGO.read_bytes())).render(p, QRectF(0, 0, tam, tam))
    p.end()
    return img


def texto(p: QPainter, x: float, y: float, w: float, h: float, cadena: str, tam: int, peso,
          color, flags=Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop, espaciado: float = 0.0) -> None:
    p.setFont(fuente(tam, peso, espaciado))
    if isinstance(color, QColor):
        p.setPen(color)
    else:
        p.setPen(QColor(color))
    p.drawText(QRectF(x, y, w, h), int(flags), cadena)


def texto_gradiente(p: QPainter, x: float, y: float, w: float, h: float, cadena: str, tam: int, peso,
                    izq: str, der: str) -> None:
    p.setFont(fuente(tam, peso))
    grad = QLinearGradient(x, y, x + w, y + h)
    grad.setColorAt(0.0, QColor(izq))
    grad.setColorAt(1.0, QColor(der))
    p.setPen(QPen(grad, 1))
    p.drawText(QRectF(x, y, w, h), int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop), cadena)


def generar_avatar() -> None:
    tam = 1024
    img = logo_cuadrado(tam)
    ruta = SALIDA / "youtube-avatar-1024.png"
    img.save(str(ruta), "PNG")
    print("Avatar:", ruta.name, f"{tam}x{tam}", f"{ruta.stat().st_size / 1024:.0f} KB")


def generar_marca_agua() -> None:
    tam = 150
    img = QImage(tam, tam, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(Qt.GlobalColor.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.drawImage(QRectF(5, 5, 140, 140), logo_svg(140))
    p.end()
    ruta = SALIDA / "youtube-watermark-150.png"
    img.save(str(ruta), "PNG")
    print("Marca de agua:", ruta.name, f"{tam}x{tam}", f"{ruta.stat().st_size / 1024:.0f} KB")


def telefono_pequeno(p: QPainter, x: float, y: float, alto: int) -> None:
    captura = QImage(str(CAPTURA))
    ancho = round(alto * captura.width() / captura.height())
    borde = 8
    mw, mh = ancho + borde * 2, alto + borde * 2
    # Sombra.
    p.setPen(Qt.PenStyle.NoPen)
    for i in range(9):
        p.setBrush(QColor(0, 0, 0, int(46 * (1 - i / 9) ** 2)))
        p.drawRoundedRect(QRectF(x - i * 2, y + 12 - i * 1.2, mw + i * 4, mh + i * 4), 36 + i, 36 + i)
    grad = QLinearGradient(x, y, x + mw, y + mh)
    grad.setColorAt(0.0, QColor("#3A4763"))
    grad.setColorAt(0.5, QColor("#151D2E"))
    grad.setColorAt(1.0, QColor("#0A0E18"))
    p.setBrush(grad)
    p.setPen(QPen(QColor(255, 255, 255, 42), 1.2))
    p.drawRoundedRect(QRectF(x, y, mw, mh), 38, 38)
    pantalla = QPainterPath()
    pantalla.addRoundedRect(QRectF(x + borde, y + borde, ancho, alto), 31, 31)
    p.save()
    p.setClipPath(pantalla)
    p.drawImage(QRectF(x + borde, y + borde, ancho, alto),
                captura.scaled(ancho, alto, Qt.AspectRatioMode.IgnoreAspectRatio,
                               Qt.TransformationMode.SmoothTransformation))
    brillo = QLinearGradient(x + borde, y + borde, x + borde, y + borde + alto * 0.35)
    brillo.setColorAt(0.0, QColor(255, 255, 255, 22))
    brillo.setColorAt(1.0, QColor(255, 255, 255, 0))
    p.fillRect(QRectF(x + borde, y + borde, ancho, alto), brillo)
    p.restore()


def generar_banner() -> None:
    W, H = 2560, 1440
    img = QImage(W, H, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(QColor("#070B14"))
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

    fondo = QLinearGradient(0, 0, W, H)
    fondo.setColorAt(0.0, QColor("#070B14"))
    fondo.setColorAt(0.55, QColor("#0A1022"))
    fondo.setColorAt(1.0, QColor("#120D2B"))
    p.fillRect(0, 0, W, H, fondo)
    for cx, cy, r, c in ((2100, 150, 900, QColor(107, 70, 229, 115)), (380, 1320, 800, QColor(53, 102, 240, 105)),
                         (1320, 720, 700, QColor(53, 170, 255, 35))):
        g = QRadialGradient(QPointF(cx, cy), r)
        g.setColorAt(0.0, c)
        g.setColorAt(1.0, QColor(c.red(), c.green(), c.blue(), 0))
        p.fillRect(0, 0, W, H, g)
    p.setPen(Qt.PenStyle.NoPen)
    for gy in range(40, H, 80):
        for gx in range(40, W, 80):
            p.setBrush(QColor(255, 255, 255, 18))
            p.drawEllipse(QPointF(gx, gy), 2.0, 2.0)
    p.setBrush(Qt.BrushStyle.NoBrush)
    for radio, alfa in ((420, 22), (560, 14), (720, 9)):
        p.setPen(QPen(QColor(255, 255, 255, alfa), 2))
        p.drawEllipse(QPointF(2040, 720), radio, radio * 0.7)

    # Zona segura de YouTube: 1546 x 423 centrada (x 507..2053, y 508..931).
    x0, y0, sw, sh = 507, 508, 1546, 423

    p.drawImage(QRectF(x0 + 24, y0 + 72, 140, 140), logo_svg(560))
    texto(p, x0 + 192, y0 + 48, 1000, 122, "Navegador Móvil", 88, QFont.Weight.Black, "#FFFFFF")
    texto_gradiente(p, x0 + 196, y0 + 162, 950, 62, "Internet, más simple. Más tuyo.", 38, QFont.Weight.DemiBold,
                    "#8FB2FF", "#D8B8FF")
    # Píldoras.
    pildoras = [("PC 1.2.0", "#7C9DFF"), ("iPhone 1.2.0", "#C4A7FF"), ("Gratis · En español", "#3DDC97")]
    x = x0 + 196
    for etiqueta, punto in pildoras:
        f = fuente(23, QFont.Weight.DemiBold)
        ancho = QFontMetrics(f).horizontalAdvance(etiqueta) + 36 + 22
        p.setPen(QPen(QColor(255, 255, 255, 34), 1.2))
        p.setBrush(QColor(255, 255, 255, 16))
        p.drawRoundedRect(QRectF(x, y0 + 250, ancho, 46), 23, 23)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(punto))
        p.drawEllipse(QPointF(x + 20, y0 + 273), 5, 5)
        texto(p, x + 34, y0 + 250, ancho - 40, 46, etiqueta, 23, QFont.Weight.DemiBold, "#F3F6FF",
              Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
        x += ancho + 12
    # URL.
    f = fuente(27, QFont.Weight.DemiBold)
    p.setFont(f)
    p.setPen(QColor("#D4DFF5"))
    p.drawText(QRectF(x0 + 196, y0 + 322, 900, 44), int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter),
               "navegador-movil.beacon.host")
    # Teléfono dentro de la zona segura.
    telefono_pequeno(p, x0 + sw - 232, y0 + 14, 380)
    p.end()
    ruta = SALIDA / "youtube-banner-2560x1440.png"
    img.save(str(ruta), "PNG")
    print("Banner:", ruta.name, f"{W}x{H}", f"{ruta.stat().st_size / 1024:.0f} KB")


def main() -> int:
    generar_avatar()
    generar_marca_agua()
    generar_banner()
    (SALIDA / "descripcion-canal.txt").write_text(
        "Navegador Móvil es un navegador gratuito con mentalidad móvil para PC e iPhone. "
        "Rápido, en español y con la privacidad activada desde el primer clic: bloqueo de rastreadores, "
        "HTTPS obligatorio, modo privado, catálogo de 37 apps y cero telemetría.\n\n"
        "Web oficial y descargas: https://navegador-movil.beacon.host\n\n"
        "En este canal publicamos novedades, trucos y vídeos sobre Navegador Móvil.",
        encoding="utf-8",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
