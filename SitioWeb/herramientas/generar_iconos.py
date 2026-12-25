#!/usr/bin/env python3
"""Genera los iconos PNG y la imagen social (og.png) del sitio.

Requiere PySide6 (el mismo entorno del proyecto de PC). Uso:
    NavegadorMovil\\.venv\\Scripts\\python.exe SitioWeb\\herramientas\\generar_iconos.py
"""
from __future__ import annotations

import math
import os
import sys
from pathlib import Path

if sys.platform == "win32":
    os.environ.setdefault("QT_QPA_PLATFORM", "windows")

RAIZ = Path(__file__).resolve().parents[1]
ASSETS = RAIZ / "assets"
ASSETS.mkdir(parents=True, exist_ok=True)

from PySide6.QtCore import QByteArray, QPointF, QRectF, Qt  # noqa: E402
from PySide6.QtGui import (  # noqa: E402
    QColor,
    QFont,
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


def dibujar_logo(p: QPainter, x: float, y: float, size: float, radio: float = 0.0) -> None:
    """Dibuja el icono de la app. radio=0 deja el fondo completo (icono maskable)."""
    rect = QRectF(x, y, size, size)
    path = QPainterPath()
    if radio > 0:
        path.addRoundedRect(rect, size * radio, size * radio)
    else:
        path.addRect(rect)
    grad = QLinearGradient(x, y, x + size, y + size)
    grad.setColorAt(0.0, QColor("#3566F0"))
    grad.setColorAt(0.55, QColor("#5B5CF5"))
    grad.setColorAt(1.0, QColor("#8B4DFF"))
    p.fillPath(path, grad)

    p.save()
    p.setClipPath(path)
    brillo = QRadialGradient(QPointF(x + size * 0.34, y + size * 0.1), size * 0.9)
    brillo.setColorAt(0.0, QColor(255, 255, 255, 72))
    brillo.setColorAt(1.0, QColor(255, 255, 255, 0))
    p.fillRect(rect, brillo)
    p.restore()

    icono = size * 0.56
    renderer = QSvgRenderer(QByteArray(COMPAS.encode("utf-8")))
    renderer.render(p, QRectF(x + (size - icono) / 2, y + (size - icono) / 2, icono, icono))


def guardar_icono(nombre: str, size: int) -> None:
    imagen = QImage(size, size, QImage.Format.Format_RGBA8888)
    imagen.fill(Qt.GlobalColor.transparent)
    p = QPainter(imagen)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
    # Fondo a sangre (sin transparencia): el compás queda dentro de la zona segura maskable.
    dibujar_logo(p, 0, 0, size, radio=0.0)
    p.end()
    ruta = ASSETS / nombre
    imagen.save(str(ruta), "PNG")
    print("Icono:", ruta.name, f"{size}x{size}")


def fuente(peso: int, tam: int) -> QFont:
    f = QFont("Segoe UI")
    f.setPixelSize(tam)
    f.setWeight(QFont.Weight(peso))
    return f


def generar_og() -> None:
    ancho, alto = 1200, 630
    imagen = QImage(ancho, alto, QImage.Format.Format_RGBA8888)
    p = QPainter(imagen)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)

    # Fondo oscuro con halos de marca.
    fondo = QLinearGradient(0, 0, ancho, alto)
    fondo.setColorAt(0.0, QColor("#0A0E18"))
    fondo.setColorAt(0.6, QColor("#0D1426"))
    fondo.setColorAt(1.0, QColor("#141031"))
    p.fillRect(QRectF(0, 0, ancho, alto), fondo)

    for cx, cy, r, color in (
        (980, 120, 460, QColor(107, 70, 229, 120)),
        (1120, 520, 360, QColor(53, 102, 240, 110)),
        (120, 620, 300, QColor(53, 190, 255, 50)),
    ):
        radial = QRadialGradient(QPointF(cx, cy), r)
        radial.setColorAt(0.0, color)
        radial.setColorAt(1.0, QColor(color.red(), color.green(), color.blue(), 0))
        p.fillRect(QRectF(0, 0, ancho, alto), radial)

    # Icono grande a la derecha, con marco suave.
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(255, 255, 255, 16))
    p.drawRoundedRect(QRectF(790, 105, 340, 340), 84, 84)
    dibujar_logo(p, 812, 127, 296, radio=0.29)

    # Marca y textos.
    p.setPen(QColor("#FFFFFF"))
    p.setFont(fuente(QFont.Weight.Bold, 28))
    p.drawText(80, 118, "NAVEGADOR MÓVIL")

    p.setFont(fuente(QFont.Weight.Black, 82))
    p.setPen(QColor("#FFFFFF"))
    p.drawText(76, 222, "Internet,")
    p.drawText(76, 310, "más simple.")

    p.setFont(fuente(QFont.Weight.Bold, 58))
    grad = QLinearGradient(76, 340, 620, 410)
    grad.setColorAt(0.0, QColor("#7C9CFF"))
    grad.setColorAt(1.0, QColor("#C09AFF"))
    p.setPen(QPen(grad, 1))
    p.drawText(76, 382, "Más tuyo.")

    p.setPen(QColor("#B8C5DE"))
    p.setFont(fuente(QFont.Weight.Medium, 26))
    p.drawText(80, 444, "Navegador gratuito para PC e iPhone.")
    p.drawText(80, 480, "Privacidad activa, 37 apps y modo privado, en español.")

    # Píldoras inferiores.
    etiquetas = ["PC 1.2.0", "iPhone 1.2.0", "44 rastreadores bloqueados"]
    x = 80
    p.setFont(fuente(QFont.Weight.DemiBold, 20))
    for texto in etiquetas:
        ancho_texto = p.fontMetrics().horizontalAdvance(texto)
        ancho_pildora = ancho_texto + 40
        rect = QRectF(x, 530, ancho_pildora, 46)
        p.setPen(QPen(QColor(255, 255, 255, 42), 1.2))
        p.setBrush(QColor(255, 255, 255, 14))
        p.drawRoundedRect(rect, 23, 23)
        p.setPen(QColor("#E8EDFB"))
        p.drawText(rect, int(Qt.AlignmentFlag.AlignCenter), texto)
        x += ancho_pildora + 12

    p.end()
    ruta = ASSETS / "og.png"
    imagen.save(str(ruta), "PNG")
    print("Imagen social:", ruta.name, f"{ancho}x{alto}")


def main() -> int:
    guardar_icono("icono-192.png", 192)
    guardar_icono("icono-512.png", 512)
    guardar_icono("apple-touch-icon.png", 180)
    generar_og()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
