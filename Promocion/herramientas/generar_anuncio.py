#!/usr/bin/env python3
"""Genera el anuncio de YouTube (16:9, 24 s) y la miniatura de Navegador Móvil.

Usa capturas reales de la app y del sitio, QPainter para la animación, un QR real
hacia la web oficial y una banda sonora sintetizada. Requiere PySide6,
imageio-ffmpeg y qrcode:

    pip install imageio-ffmpeg qrcode

Uso:
    NavegadorMovil\\.venv\\Scripts\\python.exe Promocion\\herramientas\\generar_anuncio.py
    NavegadorMovil\\.venv\\Scripts\\python.exe Promocion\\herramientas\\generar_anuncio.py --preview
"""
from __future__ import annotations

import functools
import math
import os
import random
import struct
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

if sys.platform == "win32":
    os.environ.setdefault("QT_QPA_PLATFORM", "windows")

RAIZ = Path(__file__).resolve().parents[2]
SALIDA = RAIZ / "Promocion"
CAPTURAS = RAIZ / "NavegadorMovil" / "docs"
WEB_DOCS = RAIZ / "SitioWeb" / "docs"
LOGO = RAIZ / "SitioWeb" / "assets" / "logo.svg"
URL_WEB = "https://navegador-movil.beacon.host/"

from PySide6.QtCore import QByteArray, QPointF, QRectF, Qt  # noqa: E402
from PySide6.QtGui import (  # noqa: E402
    QBrush,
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
import qrcode  # noqa: E402
import qrcode.image.svg  # noqa: E402

APP = QGuiApplication.instance() or QGuiApplication([])

W, H, FPS = 1280, 720, 30
DURACION = 24.0
FADE = 0.55

BLACK = QFont.Weight.Black
EXTRABOLD = QFont.Weight.ExtraBold
BOLD = QFont.Weight.Bold
DEMIBOLD = QFont.Weight.DemiBold
MEDIUM = QFont.Weight.Medium

INICIO_ESCENAS = [0.0, 3.4, 7.4, 11.4, 15.2, 19.0, DURACION]


def clamp(v: float, a: float = 0.0, b: float = 1.0) -> float:
    return max(a, min(b, v))


def ease_out(v: float) -> float:
    v = clamp(v)
    return 1.0 - (1.0 - v) ** 3


def ease_in_out(v: float) -> float:
    v = clamp(v)
    return v * v * (3.0 - 2.0 * v)


def progreso(t: float, inicio: float, duracion: float = 0.5) -> float:
    return ease_out(clamp((t - inicio) / duracion))


def color(hexa: str, alpha: int = 255) -> QColor:
    c = QColor(hexa)
    c.setAlpha(alpha)
    return c


def fuente(tam: int, peso=MEDIUM, espaciado: float = 0.0) -> QFont:
    f = QFont("Segoe UI")
    f.setPixelSize(tam)
    f.setWeight(peso)
    f.setHintingPreference(QFont.HintingPreference.PreferNoHinting)
    if espaciado:
        f.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, espaciado)
    return f


def texto(p: QPainter, x: float, y: float, w: float, h: float, cadena: str, tam: int, peso=MEDIUM,
          col: str | QColor = "#F5F8FF", alineacion=Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop,
          wrap: bool = False, espaciado: float = 0.0) -> None:
    p.setFont(fuente(tam, peso, espaciado))
    p.setPen(QColor(col) if isinstance(col, str) else col)
    flags = int(alineacion)
    if wrap:
        flags |= int(Qt.TextFlag.TextWordWrap)
    p.drawText(QRectF(x, y, w, h), flags, cadena)


def texto_degradado(p: QPainter, x: float, y: float, w: float, h: float, cadena: str, tam: int, peso,
                    izq: str, der: str, alineacion=Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop) -> None:
    p.setFont(fuente(tam, peso))
    grad = QLinearGradient(x, y, x + w, y + h)
    grad.setColorAt(0.0, QColor(izq))
    grad.setColorAt(1.0, QColor(der))
    p.setPen(QPen(QBrush(grad), 1))
    p.drawText(QRectF(x, y, w, h), int(alineacion), cadena)


def ancho_texto(cadena: str, tam: int, peso=DEMIBOLD) -> float:
    return QFontMetrics(fuente(tam, peso)).horizontalAdvance(cadena)


@functools.lru_cache(maxsize=None)
def imagen(ruta: str) -> QImage:
    return QImage(ruta)


@functools.lru_cache(maxsize=None)
def logo_render(tam: int) -> QImage:
    img = QImage(tam, tam, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(Qt.GlobalColor.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    QSvgRenderer(QByteArray(LOGO.read_bytes())).render(p, QRectF(0, 0, tam, tam))
    p.end()
    return img


@functools.lru_cache(maxsize=None)
def qr_render(tam: int) -> QImage:
    qr = qrcode.QRCode(version=None, error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=10, border=1)
    qr.add_data(URL_WEB)
    qr.make(fit=True)
    svg = qr.make_image(image_factory=qrcode.image.svg.SvgPathImage).to_string()
    img = QImage(tam, tam, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(Qt.GlobalColor.white)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    QSvgRenderer(QByteArray(svg)).render(p, QRectF(0, 0, tam, tam))
    p.end()
    return img


def fondo(p: QPainter, t: float, acento_a: str, acento_b: str) -> None:
    p.fillRect(0, 0, W, H, QColor("#070B14"))
    # Halos de color que respiran lentamente.
    cx1 = 930 + 60 * math.sin(t * 0.35)
    cy1 = 120 + 35 * math.cos(t * 0.3)
    r1 = QRadialGradient(QPointF(cx1, cy1), 640)
    c1 = QColor(acento_a)
    r1.setColorAt(0.0, QColor(c1.red(), c1.green(), c1.blue(), 105))
    r1.setColorAt(0.55, QColor(c1.red(), c1.green(), c1.blue(), 28))
    r1.setColorAt(1.0, QColor(c1.red(), c1.green(), c1.blue(), 0))
    p.fillRect(0, 0, W, H, r1)
    cx2 = 260 + 70 * math.cos(t * 0.28)
    cy2 = 620 + 40 * math.sin(t * 0.33)
    r2 = QRadialGradient(QPointF(cx2, cy2), 600)
    c2 = QColor(acento_b)
    r2.setColorAt(0.0, QColor(c2.red(), c2.green(), c2.blue(), 90))
    r2.setColorAt(0.6, QColor(c2.red(), c2.green(), c2.blue(), 20))
    r2.setColorAt(1.0, QColor(c2.red(), c2.green(), c2.blue(), 0))
    p.fillRect(0, 0, W, H, r2)

    # Retícula de puntos muy discreta.
    p.setPen(Qt.PenStyle.NoPen)
    for gy in range(40, H, 80):
        for gx in range(40, W, 80):
            p.setBrush(QColor(255, 255, 255, 16))
            p.drawEllipse(QPointF(gx, gy), 1.3, 1.3)

    # Viñeta.
    vignette = QRadialGradient(QPointF(W / 2, H / 2), 760)
    vignette.setColorAt(0.55, QColor(0, 0, 0, 0))
    vignette.setColorAt(1.0, QColor(0, 0, 0, 140))
    p.fillRect(0, 0, W, H, vignette)


@functools.lru_cache(maxsize=None)
def telefono_cache(ruta: str, alto_pantalla: int) -> tuple[QImage, int, int, int]:
    """Devuelve (imagen con sombra, margen, ancho marco, alto marco)."""
    captura = imagen(ruta)
    ancho_pantalla = round(alto_pantalla * captura.width() / captura.height())
    borde = 11
    marco_w = ancho_pantalla + borde * 2
    marco_h = alto_pantalla + borde * 2
    margen = 48
    lienzo_w = marco_w + margen * 2
    lienzo_h = marco_h + margen * 2 + 28
    img = QImage(lienzo_w, lienzo_h, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(Qt.GlobalColor.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
    ox, oy = margen, margen

    # Sombra suave por capas.
    p.setPen(Qt.PenStyle.NoPen)
    for i in range(12):
        alfa = int(58 * (1 - i / 12) ** 2)
        p.setBrush(QColor(0, 0, 0, alfa))
        crecer = i * 2.4
        p.drawRoundedRect(QRectF(ox - crecer, oy + 14 - crecer * 0.35, marco_w + crecer * 2, marco_h + crecer * 2 + 8), 48 + crecer, 48 + crecer)

    # Marco del teléfono.
    marco = QLinearGradient(ox, oy, ox + marco_w, oy + marco_h)
    marco.setColorAt(0.0, QColor("#3A4763"))
    marco.setColorAt(0.45, QColor("#151D2E"))
    marco.setColorAt(1.0, QColor("#0A0E18"))
    p.setBrush(marco)
    p.setPen(QPen(QColor(255, 255, 255, 38), 1.3))
    p.drawRoundedRect(QRectF(ox, oy, marco_w, marco_h), 42, 42)
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(QPen(QColor(255, 255, 255, 20), 1))
    p.drawRoundedRect(QRectF(ox + 4, oy + 4, marco_w - 8, marco_h - 8), 38, 38)

    # Pantalla.
    sx, sy = ox + borde, oy + borde
    pantalla = QPainterPath()
    pantalla.addRoundedRect(QRectF(sx, sy, ancho_pantalla, alto_pantalla), 31, 31)
    p.save()
    p.setClipPath(pantalla)
    escalada = captura.scaled(ancho_pantalla, alto_pantalla, Qt.AspectRatioMode.IgnoreAspectRatio,
                              Qt.TransformationMode.SmoothTransformation)
    p.drawImage(QRectF(sx, sy, ancho_pantalla, alto_pantalla), escalada)
    brillo = QLinearGradient(sx, sy, sx, sy + alto_pantalla * 0.4)
    brillo.setColorAt(0.0, QColor(255, 255, 255, 20))
    brillo.setColorAt(1.0, QColor(255, 255, 255, 0))
    p.fillRect(QRectF(sx, sy, ancho_pantalla, alto_pantalla), brillo)
    p.restore()

    # Botón lateral.
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("#2A3650"))
    p.drawRoundedRect(QRectF(ox + marco_w - 1, oy + 92, 4, 54), 2, 2)
    p.end()
    return img, margen, marco_w, marco_h


def dibujar_telefono(p: QPainter, ruta: str, centro_x: float, arriba: float, alto_pantalla: int,
                     flotar: float = 0.0, alfa: float = 1.0) -> None:
    if alfa <= 0.01:
        return
    img, margen, marco_w, _ = telefono_cache(ruta, alto_pantalla)
    p.save()
    p.setOpacity(alfa)
    x = centro_x - marco_w / 2 - margen
    y = arriba - margen + flotar
    p.drawImage(QPointF(x, y), img)
    p.restore()


def halo_telefono(p: QPainter, cx: float, cy: float, color_hex: str, radio: float = 340, alfa: int = 1.0) -> None:
    if alfa <= 0.01:
        return
    c = QColor(color_hex)
    grad = QRadialGradient(QPointF(cx, cy), radio)
    grad.setColorAt(0.0, QColor(c.red(), c.green(), c.blue(), int(120 * alfa)))
    grad.setColorAt(0.55, QColor(c.red(), c.green(), c.blue(), int(40 * alfa)))
    grad.setColorAt(1.0, QColor(c.red(), c.green(), c.blue(), 0))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(grad)
    p.drawEllipse(QPointF(cx, cy), radio, radio)


def dibujar_pildora(p: QPainter, x: float, y: float, etiqueta: str, tam: int = 18,
                    fondo_hex: str = "rgba", alfa: float = 1.0, punto: str | None = None) -> float:
    f = fuente(tam, DEMIBOLD)
    fm = QFontMetrics(f)
    pad_x, pad_y = 18, 10
    ancho = fm.horizontalAdvance(etiqueta) + pad_x * 2 + (20 if punto else 0)
    alto = tam + pad_y * 2 + 2
    p.save()
    p.setOpacity(alfa)
    p.setPen(QPen(QColor(255, 255, 255, 34), 1))
    p.setBrush(QColor(255, 255, 255, 16))
    p.drawRoundedRect(QRectF(x, y, ancho, alto), alto / 2, alto / 2)
    tx = x + pad_x
    if punto:
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(punto))
        p.drawEllipse(QPointF(x + 19, y + alto / 2), 4.5, 4.5)
        tx += 20
    p.setFont(f)
    p.setPen(QColor("#F3F6FF"))
    p.drawText(QRectF(tx, y, ancho, alto), int(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft), etiqueta)
    p.restore()
    return ancho


def fila_pildoras(p: QPainter, x: float, y: float, elementos: list[tuple[str, str | None]], tam: int = 18,
                  alfa: float = 1.0, centrado_en: float | None = None) -> None:
    separacion = 12
    anchos = []
    for etiqueta, punto in elementos:
        f = fuente(tam, DEMIBOLD)
        ancho = QFontMetrics(f).horizontalAdvance(etiqueta) + 18 * 2 + (20 if punto else 0)
        anchos.append(ancho)
    total = sum(anchos) + separacion * (len(elementos) - 1)
    cursor = centrado_en - total / 2 if centrado_en is not None else x
    for (etiqueta, punto), ancho in zip(elementos, anchos):
        dibujar_pildora(p, cursor, y, etiqueta, tam=tam, alfa=alfa, punto=punto)
        cursor += ancho + separacion


def dibujar_etiqueta(p: QPainter, x: float, y: float, texto_: str, color_hex: str, alfa: float) -> None:
    if alfa <= 0.01:
        return
    p.save()
    p.setOpacity(alfa)
    texto(p, x, y, 600, 30, texto_, 17, BOLD, color_hex, espaciado=2.4)
    p.restore()


def dibujar_vinetas(p: QPainter, x: float, y: float, elementos: list[tuple[str, str]], t: float,
                    retardo: float = 0.0, tam: int = 23, paso: float = 48, acento: str = "#3DDC97") -> None:
    for i, (titulo, detalle) in enumerate(elementos):
        pr = progreso(t, retardo + i * 0.13, 0.45)
        if pr <= 0.01:
            continue
        desplazamiento = (1 - pr) * 26
        yy = y + i * paso
        p.save()
        p.setOpacity(pr)
        # Círculo con check.
        cx, cy = x + 16 + desplazamiento, yy + 19
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(acento))
        p.setOpacity(pr * 0.16)
        p.drawEllipse(QPointF(cx, cy), 16, 16)
        p.setOpacity(pr)
        p.setBrush(QColor(acento))
        p.drawEllipse(QPointF(cx, cy), 11.5, 11.5)
        p.setPen(QPen(QColor("#08111C"), 2.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawLine(QPointF(cx - 5, cy + 0.5), QPointF(cx - 1.2, cy + 4.2))
        p.drawLine(QPointF(cx - 1.2, cy + 4.2), QPointF(cx + 5.6, cy - 4.1))
        p.setPen(QColor("#EDF2FF"))
        texto(p, x + 42 + desplazamiento, yy, 560, 38, titulo, tam, DEMIBOLD)
        p.restore()


def dibujar_parrafo(p: QPainter, x: float, y: float, w: float, h: float, cadena: str, tam: int, alfa: float,
                    color_hex: str = "#B9C6E2") -> None:
    if alfa <= 0.01:
        return
    p.save()
    p.setOpacity(alfa)
    texto(p, x, y, w, h, cadena, tam, MEDIUM, color_hex, wrap=True)
    p.restore()


# --------------------------------------------------------------------------- #
# Escenas
# --------------------------------------------------------------------------- #

def escena_marca(p: QPainter, t: float) -> None:
    fondo(p, t, "#2E5BEA", "#8B4DFF")
    # Anillos decorativos.
    p.setBrush(Qt.BrushStyle.NoBrush)
    for radio, alfa in ((250, 26), (340, 18), (450, 11)):
        p.setPen(QPen(QColor(255, 255, 255, alfa), 1.2))
        p.drawEllipse(QPointF(W / 2, 360), radio + 10 * math.sin(t * 0.4), radio * 0.68)

    a_logo = progreso(t, 0.0, 0.8)
    if a_logo > 0.01:
        p.save()
        p.setOpacity(a_logo)
        escala = 0.86 + 0.14 * a_logo
        lado = 168 * escala
        cx, cy = W / 2 - lado / 2, 84 + (168 - lado) / 2
        p.setPen(QPen(QColor(255, 255, 255, 52), 1.5))
        p.setBrush(QColor(255, 255, 255, 20))
        p.drawRoundedRect(QRectF(cx, cy, lado, lado), 46, 46)
        p.drawImage(QRectF(cx + lado * 0.12, cy + lado * 0.12, lado * 0.76, lado * 0.76), logo_render(140))
        p.restore()

    a_titulo = progreso(t, 0.3, 0.65)
    if a_titulo > 0.01:
        p.save()
        p.setOpacity(a_titulo)
        texto(p, 0, 286 + (1 - a_titulo) * 24, W, 104, "Navegador Móvil", 82, BLACK, "#FFFFFF",
              Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
        p.restore()

    a_sub = progreso(t, 0.65, 0.65)
    if a_sub > 0.01:
        p.save()
        p.setOpacity(a_sub)
        texto_degradado(p, 0, 392, W, 58, "Internet, más simple. Más tuyo.", 36, DEMIBOLD,
                        "#93B2FF", "#D7B7FF", Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
        p.restore()

    a_pills = progreso(t, 1.0, 0.6)
    if a_pills > 0.01:
        fila_pildoras(p, 0, 468, [("PC 1.2.0", "#6F92FF"), ("iPhone 1.2.0", "#C2A5FF"), ("Gratis · En español", "#3DDC97")],
                      tam=19, alfa=a_pills, centrado_en=W / 2)

    a_pie = progreso(t, 1.35, 0.6)
    if a_pie > 0.01:
        p.save()
        p.setOpacity(a_pie * 0.9)
        texto(p, 0, 620, W, 30, "Buscador  ·  37 apps  ·  Anti-rastreadores  ·  Modo privado", 19, MEDIUM,
              "#93A4C6", Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop, espaciado=1.2)
        p.restore()


def escena_inicio(p: QPainter, t: float) -> None:
    fondo(p, t, "#3566F0", "#6B46E5")
    pr_telefono = progreso(t, 0.0, 0.75)
    flotar = math.sin(t * 1.15) * 6.0
    halo_telefono(p, 942, 360, "#4F7DFF", 360, pr_telefono)
    dibujar_telefono(p, str(CAPTURAS / "captura_inicio.png"), 942 + (1 - pr_telefono) * 60, 70, 574,
                     flotar=flotar, alfa=pr_telefono)

    a0 = progreso(t, 0.05, 0.5)
    dibujar_etiqueta(p, 90, 112, "TU NAVEGADOR", "#8FB1FF", a0)
    a1 = progreso(t, 0.12, 0.6)
    if a1 > 0.01:
        p.save()
        p.setOpacity(a1)
        texto(p, 84, 148 + (1 - a1) * 24, 590, 190, "Tu navegador,\nsimple y rápido.", 70, BLACK, "#FFFFFF")
        p.restore()
    a2 = progreso(t, 0.35, 0.6)
    dibujar_parrafo(p, 90, 344, 540, 96,
                    "Buscador inteligente, modo privado y protección contra rastreadores desde el primer clic.",
                    25, a2)
    dibujar_vinetas(p, 90, 462, [
        ("Buscador con 6 motores y direcciones", ""),
        ("Bloqueo de rastreadores y anuncios", ""),
        ("HTTPS obligatorio y DNT / GPC", ""),
    ], t, retardo=0.45, acento="#4F7DFF")


def escena_apps(p: QPainter, t: float) -> None:
    fondo(p, t, "#6B46E5", "#2FA7D8")
    pr_telefono = progreso(t, 0.0, 0.75)
    flotar = math.sin(t * 1.1) * 6.0
    halo_telefono(p, 340, 360, "#7B61FF", 350, pr_telefono)
    dibujar_telefono(p, str(CAPTURAS / "captura_apps.png"), 340 - (1 - pr_telefono) * 60, 70, 574,
                     flotar=flotar, alfa=pr_telefono)

    a0 = progreso(t, 0.05, 0.5)
    dibujar_etiqueta(p, 660, 112, "CATÁLOGO DE APPS", "#C5B2FF", a0)
    a1 = progreso(t, 0.12, 0.6)
    if a1 > 0.01:
        p.save()
        p.setOpacity(a1)
        texto(p, 654, 146 + (1 - a1) * 24, 560, 92, "37 apps.", 72, BLACK, "#FFFFFF")
        texto_degradado(p, 654, 228, 560, 92, "9 categorías.", 72, BLACK, "#7FA3FF", "#D1A2FF")
        p.restore()
    a2 = progreso(t, 0.35, 0.6)
    dibujar_parrafo(p, 660, 342, 530, 88,
                    "Tus webs de siempre, ordenadas y a un clic. Fija tus favoritas en Mis apps y crea tus propios accesos.",
                    24, a2)

    apps = [("G", "#4285F4", False), ("IG", "#D62976", False), ("X", "#1B1F2A", False),
            ("wa", "#25D366", False), ("▶", "#FF0033", False), ("ML", "#FFE600", True),
            ("M", "#EA4335", False), ("W", "#3B3D42", False)]
    tam_tile, separacion = 56, 10
    for i, (glifo, color_hex, oscuro) in enumerate(apps):
        pr = progreso(t, 0.5 + i * 0.07, 0.45)
        if pr <= 0.01:
            continue
        x = 660 + i * (tam_tile + separacion)
        y = 446 + (1 - pr) * 20 + math.sin(t * 1.4 + i * 0.7) * 4.0
        p.save()
        p.setOpacity(pr)
        grad = QLinearGradient(x, y, x + tam_tile, y + tam_tile)
        base = QColor(color_hex)
        grad.setColorAt(0.0, base.lighter(118))
        grad.setColorAt(1.0, base.darker(112))
        p.setPen(QPen(QColor(255, 255, 255, 36), 1))
        p.setBrush(grad)
        p.drawRoundedRect(QRectF(x, y, tam_tile, tam_tile), 17, 17)
        p.setFont(fuente(25 if len(glifo) == 1 else 21, EXTRABOLD))
        p.setPen(QColor("#171C28") if oscuro else QColor("#FFFFFF"))
        p.drawText(QRectF(x, y, tam_tile, tam_tile), int(Qt.AlignmentFlag.AlignCenter), glifo)
        p.restore()

    a_cats = progreso(t, 1.1, 0.55)
    if a_cats > 0.01:
        p.save()
        p.setOpacity(a_cats)
        texto(p, 660, 538, 540, 34, "Buscadores · Redes · Mensajería · Compras · Ocio · Viajes…", 20, MEDIUM, "#AFC0DD")
        p.restore()


def escena_privada(p: QPainter, t: float) -> None:
    fondo(p, t, "#6B46E5", "#B24DFF")
    pr_telefono = progreso(t, 0.0, 0.75)
    flotar = math.sin(t * 1.1) * 6.0
    halo_telefono(p, 942, 360, "#8C63FF", 360, pr_telefono)
    dibujar_telefono(p, str(CAPTURAS / "captura_privada.png"), 942 + (1 - pr_telefono) * 60, 70, 574,
                     flotar=flotar, alfa=pr_telefono)

    a0 = progreso(t, 0.05, 0.5)
    dibujar_etiqueta(p, 90, 112, "MODO PRIVADO", "#C9B7FF", a0)
    a1 = progreso(t, 0.12, 0.6)
    if a1 > 0.01:
        p.save()
        p.setOpacity(a1)
        texto(p, 84, 148 + (1 - a1) * 24, 560, 92, "Sin rastro.", 72, BLACK, "#FFFFFF")
        texto_degradado(p, 84, 230, 560, 92, "Solo tuyo.", 72, BLACK, "#A990FF", "#E0A9FF")
        p.restore()
    a2 = progreso(t, 0.35, 0.6)
    dibujar_parrafo(p, 90, 342, 520, 104,
                    "Navega sin guardar historial. Las cookies y los datos de la pestaña privada se borran al cerrarla.",
                    25, a2)
    dibujar_vinetas(p, 90, 468, [
        ("Sin historial de navegación", ""),
        ("Cookies y datos temporales", ""),
        ("Se borra todo al cerrar la pestaña", ""),
    ], t, retardo=0.45, acento="#B18BFF")


def escena_seguridad(p: QPainter, t: float) -> None:
    fondo(p, t, "#1C9B7A", "#3566F0")
    pr_telefono = progreso(t, 0.0, 0.75)
    flotar = math.sin(t * 1.1) * 6.0
    halo_telefono(p, 340, 360, "#2BC7A0", 350, pr_telefono)
    dibujar_telefono(p, str(CAPTURAS / "captura_seguridad.png"), 340 - (1 - pr_telefono) * 60, 70, 574,
                     flotar=flotar, alfa=pr_telefono)

    a0 = progreso(t, 0.05, 0.5)
    dibujar_etiqueta(p, 660, 112, "SEGURIDAD", "#6FE3BE", a0)
    a1 = progreso(t, 0.12, 0.6)
    if a1 > 0.01:
        p.save()
        p.setOpacity(a1)
        texto(p, 654, 146 + (1 - a1) * 24, 560, 92, "Privacidad", 72, BLACK, "#FFFFFF")
        texto_degradado(p, 654, 228, 560, 92, "activada.", 72, BLACK, "#5DE0C2", "#7EA8FF")
        p.restore()
    a2 = progreso(t, 0.35, 0.6)
    dibujar_parrafo(p, 660, 342, 520, 70,
                    "Protección real mientras navegas, sin configurar nada.", 25, a2)
    dibujar_vinetas(p, 660, 422, [
        ("44 dominios de rastreo bloqueados", ""),
        ("HTTPS obligatorio", ""),
        ("Do Not Track y Global Privacy Control", ""),
        ("Lista de bloqueo propia", ""),
    ], t, retardo=0.45, acento="#3DDC97", paso=46, tam=22)


def dibujar_ventana_web(p: QPainter, x: float, y: float, w: float, h: float, alfa: float) -> None:
    if alfa <= 0.01:
        return
    p.save()
    p.setOpacity(alfa)
    # Sombra.
    p.setPen(Qt.PenStyle.NoPen)
    for i in range(9):
        p.setBrush(QColor(0, 0, 0, int(42 * (1 - i / 9) ** 2)))
        p.drawRoundedRect(QRectF(x - i * 2, y + 16 - i * 1.2, w + i * 4, h + i * 4), 20 + i, 20 + i)
    p.setPen(QPen(QColor(255, 255, 255, 38), 1.2))
    p.setBrush(QColor("#101827"))
    p.drawRoundedRect(QRectF(x, y, w, h), 20, 20)
    # Barra superior.
    barra = QPainterPath()
    barra.addRoundedRect(QRectF(x, y, w, 34), 20, 20)
    barra.addRect(QRectF(x, y + 18, w, 16))
    p.save()
    p.setClipPath(barra)
    p.fillRect(QRectF(x, y, w, 34), QColor("#1A2438"))
    p.restore()
    for i, c in enumerate(("#FF6B6B", "#FFC14D", "#3DDC97")):
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(c))
        p.drawEllipse(QPointF(x + 20 + i * 17, y + 17), 4.8, 4.8)
    p.setPen(QPen(QColor(255, 255, 255, 24), 1))
    p.setBrush(QColor(255, 255, 255, 12))
    p.drawRoundedRect(QRectF(x + 88, y + 8, w - 112, 18), 9, 9)
    texto(p, x + 100, y + 8, w - 130, 18, "navegador-movil.beacon.host", 11, MEDIUM, "#C7D4EC",
          Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
    # Captura de la web recortada a la ventana.
    captura = imagen(str(WEB_DOCS / "portada_escritorio.png"))
    contenido = QPainterPath()
    contenido.addRoundedRect(QRectF(x + 2, y + 36, w - 4, h - 38), 16, 16)
    p.save()
    p.setClipPath(contenido)
    alto_fuente = round(captura.width() * (h - 38) / (w - 4))
    recorte = captura.copy(0, 0, captura.width(), min(captura.height(), alto_fuente))
    p.drawImage(QRectF(x + 2, y + 36, w - 4, h - 38), recorte.scaled(w - 4, h - 38, Qt.AspectRatioMode.IgnoreAspectRatio,
                                                                         Qt.TransformationMode.SmoothTransformation))
    p.restore()
    p.restore()


def escena_cta(p: QPainter, t: float) -> None:
    fondo(p, t, "#2E5BEA", "#7B46F0")
    a_logo = progreso(t, 0.0, 0.6)
    if a_logo > 0.01:
        p.save()
        p.setOpacity(a_logo)
        p.drawImage(QRectF(84, 88, 68, 68), logo_render(128))
        texto(p, 166, 96, 480, 44, "Navegador Móvil", 32, BOLD, "#FFFFFF")
        texto(p, 166, 136, 480, 28, "Tu navegador, simple y rápido.", 19, MEDIUM, "#AAB9D7")
        p.restore()

    a1 = progreso(t, 0.1, 0.6)
    if a1 > 0.01:
        p.save()
        p.setOpacity(a1)
        texto(p, 82, 204 + (1 - a1) * 24, 590, 90, "Pruébalo gratis.", 70, BLACK, "#FFFFFF")
        texto_degradado(p, 82, 286, 590, 74, "En PC y en iPhone.", 48, BOLD, "#8FB0FF", "#D8B4FF")
        p.restore()

    a_url = progreso(t, 0.35, 0.6)
    if a_url > 0.01:
        p.save()
        p.setOpacity(a_url)
        rect = QRectF(84, 388 + (1 - a_url) * 18, 566, 78)
        p.setPen(QPen(QColor(255, 255, 255, 46), 1.4))
        p.setBrush(QColor(255, 255, 255, 22))
        p.drawRoundedRect(rect, 18, 18)
        # Icono de globo.
        p.setPen(QPen(QColor("#9DB7FF"), 2.1))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(QPointF(rect.left() + 38, rect.center().y()), 11, 11)
        p.drawEllipse(QPointF(rect.left() + 38, rect.center().y()), 5, 11)
        p.drawLine(QPointF(rect.left() + 27, rect.center().y()), QPointF(rect.left() + 49, rect.center().y()))
        texto(p, rect.left() + 64, rect.top(), rect.width() - 78, rect.height(), "navegador-movil.beacon.host", 28, BOLD,
              "#FFFFFF", Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
        p.restore()

    a3 = progreso(t, 0.6, 0.55)
    if a3 > 0.01:
        p.save()
        p.setOpacity(a3)
        texto(p, 86, 480, 560, 32, "Visítala y descarga la app gratis. Sin registro.", 22, MEDIUM, "#B9C6E2")
        p.restore()

    a_pills = progreso(t, 0.85, 0.55)
    if a_pills > 0.01:
        p.save()
        p.setOpacity(a_pills)
        x = 84
        for etiqueta, punto in [("PC 1.2.0", "#7C9DFF"), ("iPhone 1.2.0", "#C4A7FF"), ("37 apps", "#3DDC97"),
                                ("En español", "#FFC14D")]:
            ancho = dibujar_pildora(p, x, 532, etiqueta, tam=17, alfa=a_pills, punto=punto)
            x += ancho + 10
        p.restore()

    a_web = progreso(t, 0.4, 0.7)
    dibujar_ventana_web(p, 684, 92, 530, 330, a_web)

    a_qr = progreso(t, 0.7, 0.6)
    if a_qr > 0.01:
        p.save()
        p.setOpacity(a_qr)
        qx, qy, qt = 684, 452 + (1 - a_qr) * 16, 182
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(0, 0, 0, 70))
        p.drawRoundedRect(QRectF(qx + 2, qy + 8, qt, qt), 20, 20)
        p.setPen(QPen(QColor(255, 255, 255, 60), 1))
        p.setBrush(QColor("#FFFFFF"))
        p.drawRoundedRect(QRectF(qx, qy, qt, qt), 20, 20)
        p.drawImage(QRectF(qx + 14, qy + 14, qt - 28, qt - 28), qr_render(320))
        texto(p, qx + 208, qy + 30, 360, 40, "Escanea para abrir", 26, BOLD, "#FFFFFF")
        texto(p, qx + 208, qy + 72, 360, 34, "la web y descargar gratis", 20, MEDIUM, "#B9C6E2")
        texto(p, qx + 208, qy + 112, 360, 30, "Ordenador · iPhone · Tableta", 18, MEDIUM, "#8DA0C4")
        p.restore()


ESCENAS = [escena_marca, escena_inicio, escena_apps, escena_privada, escena_seguridad, escena_cta]


def renderizar_escena(indice: int, t_local: float, t_global: float) -> QImage:
    img = QImage(W, H, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(QColor("#070B14"))
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
    ESCENAS[indice](p, t_local)
    p.end()
    return img


def renderizar_cuadro(t: float) -> QImage:
    indice = 0
    for i in range(len(INICIO_ESCENAS) - 1):
        if INICIO_ESCENAS[i] <= t < INICIO_ESCENAS[i + 1]:
            indice = i
            break
    else:
        indice = len(ESCENAS) - 1
    t_local = t - INICIO_ESCENAS[indice]
    actual = renderizar_escena(indice, t_local, t)
    if indice > 0 and t_local < FADE:
        anterior = renderizar_escena(indice - 1, INICIO_ESCENAS[indice] - INICIO_ESCENAS[indice - 1], t)
        mezcla = ease_in_out(t_local / FADE)
        # Pintar la escena actual con opacidad creciente sobre la anterior.
        final = QImage(anterior)
        p = QPainter(final)
        p.setOpacity(mezcla)
        p.drawImage(0, 0, actual)
        p.end()
        actual = final
    # Fundido de entrada y salida.
    if t < 0.45:
        p = QPainter(actual)
        p.fillRect(0, 0, W, H, QColor(0, 0, 0, int(255 * (1 - ease_in_out(t / 0.45)))))
        p.end()
    if t > DURACION - 0.8:
        p = QPainter(actual)
        p.fillRect(0, 0, W, H, QColor(0, 0, 0, int(255 * ease_in_out((t - (DURACION - 0.8)) / 0.8))))
        p.end()
    return actual


# --------------------------------------------------------------------------- #
# Miniatura
# --------------------------------------------------------------------------- #

def generar_miniatura(ruta: Path) -> None:
    img = QImage(W, H, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(QColor("#080C16"))
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
    fondo(p, 1.2, "#2E5BEA", "#8B4DFF")

    # Texto.
    p.drawImage(QRectF(58, 58, 88, 88), logo_render(160))
    texto(p, 158, 68, 500, 50, "Navegador Móvil", 42, BOLD, "#FFFFFF")
    texto_degradado(p, 58, 172, 680, 160, "Internet, más\nsimple.", 96, BLACK, "#FFFFFF", "#BFCBFF")
    texto_degradado(p, 58, 326, 680, 116, "Más tuyo.", 88, BLACK, "#8FB2FF", "#D9B8FF")
    texto(p, 62, 462, 640, 44, "Navegador gratis para PC e iPhone", 31, DEMIBOLD, "#F0F4FF")
    fila_pildoras(p, 60, 536, [("PC 1.2.0", "#7C9DFF"), ("iPhone 1.2.0", "#C4A7FF"), ("37 apps", "#3DDC97")],
                  tam=23, alfa=1.0)

    # Teléfono con la portada real a la derecha.
    halo_telefono(p, 1010, 360, "#4F7DFF", 360, 1.0)
    dibujar_telefono(p, str(CAPTURAS / "captura_inicio.png"), 1010, 108, 520)
    # Banda diagonal sutil detrás del teléfono.
    p.setPen(QPen(QColor(255, 255, 255, 26), 3))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawEllipse(QPointF(1010, 360), 300, 300)
    p.end()
    img.save(str(ruta), "PNG")
    print("Miniatura:", ruta)


# --------------------------------------------------------------------------- #
# Audio sintetizado
# --------------------------------------------------------------------------- #

def generar_audio(ruta: Path) -> None:
    sr = 44100
    n = int(DURACION * sr)
    izq = [0.0] * n
    der = [0.0] * n
    dos_pi = 2.0 * math.pi

    def sumar(muestra: int, v_izq: float, v_der: float) -> None:
        if 0 <= muestra < n:
            izq[muestra] += v_izq
            der[muestra] += v_der

    acordes = [
        (130.81, [261.63, 329.63, 392.00]),   # Do mayor
        (110.00, [220.00, 261.63, 329.63]),   # La menor
        (87.31, [174.61, 220.00, 261.63]),    # Fa mayor
        (98.00, [196.00, 246.94, 293.66]),    # Sol mayor
    ]
    duracion_acorde = 4.2
    for indice in range(6):
        inicio = max(0.0, indice * 4.0 - 0.15)
        raiz, notas = acordes[indice % len(acordes)]
        fin = min(DURACION, inicio + duracion_acorde)
        i0, i1 = int(inicio * sr), int(fin * sr)
        # Pad: acorde con ataque y caída suaves.
        for freq in notas:
            for det in (-0.25, 0.25):
                f = freq + det
                fase_l = (indice * 1.3 + freq) % dos_pi
                for i in range(i0, i1):
                    t = (i - i0) / sr
                    dur = (i1 - i0) / sr
                    env = min(1.0, t / 0.55) * min(1.0, (dur - t) / 0.85)
                    onda = math.sin(dos_pi * f * t + fase_l) + 0.28 * math.sin(dos_pi * f * 2 * t + 0.4)
                    v = 0.030 * env * onda
                    pan = 0.5 + 0.24 * det
                    sumar(i, v * (1 - pan), v * pan)
        # Bajo.
        for i in range(i0, i1):
            t = (i - i0) / sr
            dur = (i1 - i0) / sr
            env = min(1.0, t / 0.12) * min(1.0, (dur - t) / 0.4)
            v = 0.060 * env * math.sin(dos_pi * raiz * t)
            sumar(i, v, v)
        # Arpegio brillante.
        secuencia = [notas[0] * 2, notas[1] * 2, notas[2] * 2, notas[1] * 2,
                     notas[0] * 4 * 0.5, notas[2] * 2, notas[1] * 2, notas[0] * 2]
        for paso in range(10):
            inicio_nota = indice * 4.0 + 0.15 + paso * 0.375
            if inicio_nota > DURACION - 0.7:
                continue
            f = secuencia[paso % len(secuencia)]
            dur_nota = 0.65
            j0, j1 = int(inicio_nota * sr), min(n, int((inicio_nota + dur_nota) * sr))
            pan = 0.36 if paso % 2 == 0 else 0.64
            for i in range(j0, j1):
                t = (i - j0) / sr
                env = math.exp(-t * 6.5) * min(1.0, t / 0.008)
                v = 0.055 * env * (math.sin(dos_pi * f * t) + 0.24 * math.sin(dos_pi * f * 2 * t))
                sumar(i, v * (1 - pan), v * pan)
                for retardo, factor in ((0.24, 0.32), (0.48, 0.15)):
                    k = i + int(retardo * sr)
                    if k < n:
                        sumar(k, v * (1 - pan) * factor, v * pan * factor)

    # Fundido global y normalización suave.
    for i in range(n):
        t = i / sr
        env = 1.0
        if t < 0.8:
            env *= t / 0.8
        if t > DURACION - 1.2:
            env *= max(0.0, (DURACION - t) / 1.2)
        izq[i] *= env
        der[i] *= env
    pico = max(max(abs(v) for v in izq), max(abs(v) for v in der), 1e-9)
    escala = 0.82 / pico
    with wave.open(str(ruta), "wb") as wav:
        wav.setnchannels(2)
        wav.setsampwidth(2)
        wav.setframerate(sr)
        cuadros = bytearray()
        for l, r in zip(izq, der):
            li = int(clamp(l * escala * 0.72, -1, 1) * 32767)
            ri = int(clamp(r * escala * 0.72, -1, 1) * 32767)
            cuadros += struct.pack("<hh", li, ri)
        wav.writeframes(bytes(cuadros))
    print("Audio:", ruta)


# --------------------------------------------------------------------------- #
# Principal
# --------------------------------------------------------------------------- #

def main() -> int:
    SALIDA.mkdir(parents=True, exist_ok=True)
    preview = "--preview" in sys.argv
    if preview:
        for t in (1.8, 5.2, 9.2, 13.2, 17.0, 21.5):
            cuadro = renderizar_cuadro(t)
            ruta = SALIDA / f"vista_{t:04.1f}.png"
            cuadro.save(str(ruta), "PNG")
            print("Vista previa:", ruta)
        generar_miniatura(SALIDA / "miniatura-youtube.png")
        return 0

    import imageio_ffmpeg

    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "audio.wav"
        generar_audio(wav)
        mp4 = SALIDA / "anuncio-youtube.mp4"
        cmd = [
            ffmpeg, "-y", "-loglevel", "error",
            "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
            "-i", str(wav),
            "-c:v", "libx264", "-preset", "medium", "-crf", "22", "-pix_fmt", "yuv420p",
            "-profile:v", "high", "-level", "4.0", "-movflags", "+faststart",
            "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", "48000",
            "-c:a", "aac", "-b:a", "128k", "-shortest", str(mp4),
        ]
        proceso = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        total = int(DURACION * FPS)
        for numero in range(total):
            t = numero / FPS
            img = renderizar_cuadro(t).convertToFormat(QImage.Format.Format_RGBA8888)
            proceso.stdin.write(bytes(img.constBits()))
            if numero % 90 == 0:
                print(f"Fotograma {numero}/{total} ({t:.1f} s)", flush=True)
        proceso.stdin.close()
        codigo = proceso.wait()
        if codigo != 0:
            raise SystemExit(f"ffmpeg terminó con código {codigo}")
        print("Vídeo:", mp4, f"{mp4.stat().st_size / 1048576:.2f} MB")

    generar_miniatura(SALIDA / "miniatura-youtube.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
