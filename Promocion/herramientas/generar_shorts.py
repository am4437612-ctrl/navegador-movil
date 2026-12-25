#!/usr/bin/env python3
"""Genera 3 YouTube Shorts verticales (720x1280) de Navegador Móvil.

Requiere PySide6, imageio-ffmpeg y qrcode (ver README de Promocion).
Uso:
    NavegadorMovil\\.venv\\Scripts\\python.exe Promocion\\herramientas\\generar_shorts.py
    ... --preview   (solo fotogramas de control)
"""
from __future__ import annotations

import functools
import math
import os
import struct
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

if sys.platform == "win32":
    os.environ.setdefault("QT_QPA_PLATFORM", "windows")

RAIZ = Path(__file__).resolve().parents[2]
SALIDA = RAIZ / "Promocion" / "shorts"
CAPTURAS = RAIZ / "NavegadorMovil" / "docs"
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

W, H, FPS = 720, 1280, 30
FADE = 0.45

BLACK = QFont.Weight.Black
BOLD = QFont.Weight.Bold
DEMIBOLD = QFont.Weight.DemiBold
MEDIUM = QFont.Weight.Medium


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


def fuente(tam: int, peso=DEMIBOLD, espaciado: float = 0.0) -> QFont:
    f = QFont("Segoe UI")
    f.setPixelSize(tam)
    f.setWeight(peso)
    f.setHintingPreference(QFont.HintingPreference.PreferNoHinting)
    if espaciado:
        f.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, espaciado)
    return f


def texto(p: QPainter, x: float, y: float, w: float, h: float, cadena: str, tam: int, peso=MEDIUM,
          color="#F5F8FF", flags=Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop,
          wrap: bool = False, espaciado: float = 0.0) -> None:
    p.setFont(fuente(tam, peso, espaciado))
    p.setPen(QColor(color) if isinstance(color, str) else color)
    f = int(flags)
    if wrap:
        f |= int(Qt.TextFlag.TextWordWrap)
    p.drawText(QRectF(x, y, w, h), f, cadena)


def texto_gradiente(p: QPainter, x: float, y: float, w: float, h: float, cadena: str, tam: int, peso,
                    izq: str, der: str, flags=Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop) -> None:
    p.setFont(fuente(tam, peso))
    grad = QLinearGradient(x, y, x + w, y + h)
    grad.setColorAt(0.0, QColor(izq))
    grad.setColorAt(1.0, QColor(der))
    p.setPen(QPen(QBrush(grad), 1))
    p.drawText(QRectF(x, y, w, h), int(flags), cadena)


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
    for base_x, base_y, amp_x, amp_y, radio, hexa, alfa in (
        (560, 260, 70, 50, 700, acento_a, 115),
        (160, 1040, 60, 50, 680, acento_b, 95),
        (360, 760, 50, 40, 520, "#3566F0", 45),
    ):
        cx = base_x + amp_x * math.sin(t * 0.35 + base_x * 0.01)
        cy = base_y + amp_y * math.cos(t * 0.3 + base_y * 0.01)
        c = QColor(hexa)
        grad = QRadialGradient(QPointF(cx, cy), radio)
        grad.setColorAt(0.0, QColor(c.red(), c.green(), c.blue(), alfa))
        grad.setColorAt(0.55, QColor(c.red(), c.green(), c.blue(), alfa // 3))
        grad.setColorAt(1.0, QColor(c.red(), c.green(), c.blue(), 0))
        p.fillRect(0, 0, W, H, grad)
    p.setPen(Qt.PenStyle.NoPen)
    for gy in range(40, H, 70):
        for gx in range(40, W, 70):
            p.setBrush(QColor(255, 255, 255, 16))
            p.drawEllipse(QPointF(gx, gy), 1.5, 1.5)
    vignette = QRadialGradient(QPointF(W / 2, H / 2), 860)
    vignette.setColorAt(0.55, QColor(0, 0, 0, 0))
    vignette.setColorAt(1.0, QColor(0, 0, 0, 150))
    p.fillRect(0, 0, W, H, vignette)


@functools.lru_cache(maxsize=None)
def telefono_cache(ruta: str, alto_pantalla: int) -> tuple[QImage, int, int]:
    captura = imagen(ruta)
    ancho_pantalla = round(alto_pantalla * captura.width() / captura.height())
    borde = 10
    mw, mh = ancho_pantalla + borde * 2, alto_pantalla + borde * 2
    margen = 46
    img = QImage(mw + margen * 2, mh + margen * 2 + 26, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(Qt.GlobalColor.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
    ox, oy = margen, margen
    p.setPen(Qt.PenStyle.NoPen)
    for i in range(12):
        p.setBrush(QColor(0, 0, 0, int(64 * (1 - i / 12) ** 2)))
        crecer = i * 2.3
        p.drawRoundedRect(QRectF(ox - crecer, oy + 14 - crecer * 0.35, mw + crecer * 2, mh + crecer * 2 + 8),
                          42 + crecer, 42 + crecer)
    marco = QLinearGradient(ox, oy, ox + mw, oy + mh)
    marco.setColorAt(0.0, QColor("#3A4763"))
    marco.setColorAt(0.45, QColor("#151D2E"))
    marco.setColorAt(1.0, QColor("#0A0E18"))
    p.setBrush(marco)
    p.setPen(QPen(QColor(255, 255, 255, 38), 1.4))
    p.drawRoundedRect(QRectF(ox, oy, mw, mh), 40, 40)
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(QPen(QColor(255, 255, 255, 20), 1))
    p.drawRoundedRect(QRectF(ox + 4, oy + 4, mw - 8, mh - 8), 36, 36)
    sx, sy = ox + borde, oy + borde
    clip = QPainterPath()
    clip.addRoundedRect(QRectF(sx, sy, ancho_pantalla, alto_pantalla), 30, 30)
    p.save()
    p.setClipPath(clip)
    p.drawImage(QRectF(sx, sy, ancho_pantalla, alto_pantalla),
                captura.scaled(ancho_pantalla, alto_pantalla, Qt.AspectRatioMode.IgnoreAspectRatio,
                               Qt.TransformationMode.SmoothTransformation))
    brillo = QLinearGradient(sx, sy, sx, sy + alto_pantalla * 0.38)
    brillo.setColorAt(0.0, QColor(255, 255, 255, 20))
    brillo.setColorAt(1.0, QColor(255, 255, 255, 0))
    p.fillRect(QRectF(sx, sy, ancho_pantalla, alto_pantalla), brillo)
    p.restore()
    p.end()
    return img, margen, mw


def dibujar_telefono(p: QPainter, ruta: str, centro_x: float, arriba: float, alto_pantalla: int,
                     flotar: float = 0.0, alfa: float = 1.0) -> None:
    if alfa <= 0.01:
        return
    img, margen, mw = telefono_cache(ruta, alto_pantalla)
    p.save()
    p.setOpacity(alfa)
    p.drawImage(QPointF(centro_x - mw / 2 - margen, arriba - margen + flotar), img)
    p.restore()


def halo(p: QPainter, cx: float, cy: float, hexa: str, radio: float, alfa: float = 1.0) -> None:
    if alfa <= 0.01:
        return
    c = QColor(hexa)
    grad = QRadialGradient(QPointF(cx, cy), radio)
    grad.setColorAt(0.0, QColor(c.red(), c.green(), c.blue(), int(125 * alfa)))
    grad.setColorAt(0.55, QColor(c.red(), c.green(), c.blue(), int(40 * alfa)))
    grad.setColorAt(1.0, QColor(c.red(), c.green(), c.blue(), 0))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(grad)
    p.drawEllipse(QPointF(cx, cy), radio, radio)


def pildora_centrada(p: QPainter, y: float, etiquetas: list[tuple[str, str | None]], tam: int = 20,
                     ancho_max: float = 640, alfa: float = 1.0) -> None:
    if alfa <= 0.01:
        return
    sep = 9
    med = []
    for etiqueta, punto in etiquetas:
        f = fuente(tam, DEMIBOLD)
        ancho = QFontMetrics(f).horizontalAdvance(etiqueta) + 32 + (19 if punto else 0)
        med.append((etiqueta, punto, ancho))
    total = sum(a for _, _, a in med) + sep * (len(med) - 1)
    escala = min(1.0, ancho_max / total)
    total_escala = total * escala
    x = W / 2 - total_escala / 2
    p.save()
    p.setOpacity(alfa)
    for etiqueta, punto, ancho in med:
        aa = ancho * escala
        alto = (tam + 20) * escala
        p.setPen(QPen(QColor(255, 255, 255, 36), 1.1))
        p.setBrush(QColor(255, 255, 255, 17))
        p.drawRoundedRect(QRectF(x, y, aa, alto), alto / 2, alto / 2)
        tx = x + 16 * escala
        if punto:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(punto))
            p.drawEllipse(QPointF(x + 17 * escala, y + alto / 2), 4.6 * escala, 4.6 * escala)
            tx += 19 * escala
        p.setPen(QColor("#F3F6FF"))
        p.setFont(fuente(max(8, int(tam * escala)), DEMIBOLD))
        p.drawText(QRectF(tx, y, aa - (tx - x), alto), int(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft),
                   etiqueta)
        x += aa + sep * escala
    p.restore()


def dibujar_logo(p: QPainter, cx: float, y: float, tam: int, alfa: float = 1.0) -> None:
    if alfa <= 0.01:
        return
    p.save()
    p.setOpacity(alfa)
    p.drawImage(QRectF(cx - tam / 2, y, tam, tam), logo_render(tam))
    p.restore()


def dibujar_etiqueta_superior(p: QPainter, y: float, etiqueta: str, color_hex: str, alfa: float) -> None:
    if alfa <= 0.01:
        return
    p.save()
    p.setOpacity(alfa)
    texto(p, 40, y, W - 80, 34, etiqueta, 17, BOLD, color_hex,
          Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop, espaciado=2.6)
    p.restore()


# --------------------------------------------------------------------------- #
# Escenas genéricas
# --------------------------------------------------------------------------- #

def escena_gancho(etiqueta: str, linea1: str, linea2: str, subtitulo: str, acento_a: str, acento_b: str,
                  color1: str = "#FFFFFF", grado: tuple[str, str] = ("#8FB2FF", "#D8B8FF")) -> callable:
    def escena(p: QPainter, t: float) -> None:
        fondo(p, t, acento_a, acento_b)
        p.setBrush(Qt.BrushStyle.NoBrush)
        for radio, alfa in ((250, 26), (340, 18), (460, 10)):
            p.setPen(QPen(QColor(255, 255, 255, alfa), 1.3))
            p.drawEllipse(QPointF(W / 2, 560), radio + 8 * math.sin(t * 0.5), radio * 0.84)
        a_logo = progreso(t, 0.0, 0.7)
        dibujar_logo(p, W / 2, 190 + (1 - a_logo) * 18, 150, a_logo)
        a_lab = progreso(t, 0.25, 0.5)
        dibujar_etiqueta_superior(p, 382, etiqueta, "#93B2FF", a_lab)
        a1 = progreso(t, 0.35, 0.65)
        if a1 > 0.01:
            p.save()
            p.setOpacity(a1)
            texto(p, 30, 432 + (1 - a1) * 24, W - 60, 104, linea1, 86, BLACK, color1,
                  Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
            p.restore()
        a2 = progreso(t, 0.55, 0.65)
        if a2 > 0.01:
            p.save()
            p.setOpacity(a2)
            texto_gradiente(p, 30, 524 + (1 - a2) * 24, W - 60, 110, linea2, 92, BLACK, grado[0], grado[1],
                            Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
            p.restore()
        a3 = progreso(t, 0.9, 0.6)
        if a3 > 0.01:
            p.save()
            p.setOpacity(a3)
            texto(p, 50, 680, W - 100, 80, subtitulo, 28, MEDIUM, "#C3CFE6",
                  Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop | Qt.TextFlag.TextWordWrap)
            p.restore()
        a4 = progreso(t, 1.1, 0.6)
        pildora_centrada(p, 816, [("PC 1.2.0", "#7C9DFF"), ("iPhone 1.2.0", "#C4A7FF"), ("Gratis", "#3DDC97")],
                         tam=22, ancho_max=620, alfa=a4)

    return escena


def escena_telefono(ruta: str, etiqueta: str, linea1: str, linea2: str, subtitulo: str, pills: list[tuple[str, str | None]],
                    acento_a: str, acento_b: str, color_etiqueta: str = "#8FB1FF",
                    grado: tuple[str, str] = ("#8FB2FF", "#D8B8FF"), acento_halo: str = "#4F7DFF",
                    borde_color: str | None = None, pill_y: float = 1128, alto_pantalla: int = 640) -> callable:
    def escena(p: QPainter, t: float) -> None:
        fondo(p, t, acento_a, acento_b)
        etiqueta_pintar = borde_color or color_etiqueta
        a_lab = progreso(t, 0.02, 0.45)
        dibujar_etiqueta_superior(p, 80, etiqueta, etiqueta_pintar, a_lab)
        a1 = progreso(t, 0.1, 0.55)
        if a1 > 0.01:
            p.save()
            p.setOpacity(a1)
            texto(p, 30, 116 + (1 - a1) * 18, W - 60, 88, linea1, 76, BLACK, "#FFFFFF",
                  Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
            p.restore()
        a2 = progreso(t, 0.22, 0.55)
        if a2 > 0.01:
            p.save()
            p.setOpacity(a2)
            texto_gradiente(p, 30, 204 + (1 - a2) * 18, W - 60, 88, linea2, 76, BLACK, grado[0], grado[1],
                            Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
            p.restore()
        a3 = progreso(t, 0.42, 0.55)
        if a3 > 0.01:
            p.save()
            p.setOpacity(a3)
            texto(p, 40, 304, W - 80, 72, subtitulo, 25, MEDIUM, "#C3CFE6",
                  Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop | Qt.TextFlag.TextWordWrap)
            p.restore()
        pr_phone = progreso(t, 0.12, 0.65)
        flotar = math.sin(t * 1.15) * 5.0
        halo(p, W / 2, 735, acento_halo, 380, pr_phone)
        dibujar_telefono(p, ruta, W / 2, 404 + (1 - pr_phone) * 44, alto_pantalla, flotar=flotar, alfa=pr_phone)
        pildora_centrada(p, pill_y, pills, tam=19, ancho_max=660, alfa=progreso(t, 0.5, 0.55))

    return escena


def escena_cta(acento_a: str, acento_b: str, grado: tuple[str, str] = ("#8FB2FF", "#D9B6FF")) -> callable:
    def escena(p: QPainter, t: float) -> None:
        fondo(p, t, acento_a, acento_b)
        a_logo = progreso(t, 0.0, 0.5)
        dibujar_logo(p, W / 2, 82 + (1 - a_logo) * 16, 112, a_logo)
        a1 = progreso(t, 0.12, 0.55)
        if a1 > 0.01:
            p.save()
            p.setOpacity(a1)
            texto(p, 30, 232 + (1 - a1) * 18, W - 60, 100, "Pruébalo gratis.", 86, BLACK, "#FFFFFF",
                  Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
            p.restore()
        a2 = progreso(t, 0.26, 0.55)
        if a2 > 0.01:
            p.save()
            p.setOpacity(a2)
            texto_gradiente(p, 30, 328 + (1 - a2) * 18, W - 60, 68, "En PC y en iPhone.", 50, BOLD, grado[0], grado[1],
                            Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
            p.restore()
        # Tarjeta del QR.
        a_qr = progreso(t, 0.35, 0.6)
        if a_qr > 0.01:
            p.save()
            p.setOpacity(a_qr)
            qt = 232
            qx, qy = W / 2 - qt / 2, 430 + (1 - a_qr) * 18
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(0, 0, 0, 80))
            p.drawRoundedRect(QRectF(qx + 3, qy + 9, qt, qt), 24, 24)
            p.setPen(QPen(QColor(255, 255, 255, 70), 1.2))
            p.setBrush(QColor("#FFFFFF"))
            p.drawRoundedRect(QRectF(qx, qy, qt, qt), 24, 24)
            p.drawImage(QRectF(qx + 18, qy + 18, qt - 36, qt - 36), qr_render(360))
            p.restore()
        a_url = progreso(t, 0.55, 0.55)
        if a_url > 0.01:
            p.save()
            p.setOpacity(a_url)
            ancho_url = 620
            x = W / 2 - ancho_url / 2
            y = 714 + (1 - a_url) * 14
            p.setPen(QPen(QColor(255, 255, 255, 44), 1.4))
            p.setBrush(QColor(255, 255, 255, 22))
            p.drawRoundedRect(QRectF(x, y, ancho_url, 82), 20, 20)
            texto(p, x + 18, y, ancho_url - 36, 82, "navegador-movil.beacon.host", 36, BOLD, "#FFFFFF",
                  Qt.AlignmentFlag.AlignCenter)
            p.restore()
        a_sub = progreso(t, 0.75, 0.55)
        if a_sub > 0.01:
            p.save()
            p.setOpacity(a_sub)
            texto(p, 40, 826, W - 80, 38, "Escanea el QR o visita la web", 27, MEDIUM, "#C3CFE6",
                  Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
            p.restore()
        pildora_centrada(p, 910, [("PC 1.2.0", "#7C9DFF"), ("iPhone 1.2.0", "#C4A7FF"), ("37 apps", "#3DDC97"),
                                  ("En español", "#FFC14D")], tam=20, ancho_max=660, alfa=progreso(t, 0.9, 0.55))
        a_pie = progreso(t, 1.05, 0.55)
        if a_pie > 0.01:
            p.save()
            p.setOpacity(a_pie)
            texto(p, 40, 1034, W - 80, 76, "Buscador  ·  Privacidad  ·  Modo privado\nSin registro. Sin telemetría.",
                  23, MEDIUM, "#9EAEC9", Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
            p.restore()

    return escena


# --------------------------------------------------------------------------- #
# Definición de los tres Shorts
# --------------------------------------------------------------------------- #

SHORTS = [
    {
        "archivo": "short-1-navegador-movil.mp4",
        "titulo": "Navegador Móvil: tu navegador simple y privado en 18 segundos",
        "descripcion": "Conoce Navegador Móvil en 18 segundos: buscador con 6 motores, 37 apps, "
                       "modo privado y bloqueo de rastreadores. Gratis para PC e iPhone.\n\n"
                       "https://navegador-movil.beacon.host\n\n#NavegadorMovil #Navegador #Privacidad #PC #iPhone",
        "tono": 1.0,
        "escenas": [
            (2.5, escena_gancho("NAVEGADOR MÓVIL", "Tu navegador,", "más simple.", "Buscador, privacidad y 37 apps en un solo sitio.",
                                "#2E5BEA", "#8B4DFF")),
            (4.0, escena_telefono(str(CAPTURAS / "captura_inicio.png"), "TU NAVEGADOR", "Busca, escribe,", "navega.",
                                  "Buscador con 6 motores y direcciones inteligentes.",
                                  [("6 buscadores", "#7C9DFF"), ("Direcciones", "#C4A7FF"), ("Anti-rastreadores", "#3DDC97")],
                                  "#3566F0", "#6B46E5")),
            (4.0, escena_telefono(str(CAPTURAS / "captura_apps.png"), "CATÁLOGO DE APPS", "37 apps.", "9 categorías.",
                                  "Tus webs favoritas a un clic. Fija las tuyas en Mis apps.",
                                  [("Buscadores", "#7C9DFF"), ("Redes", "#FF6B9E"), ("Compras", "#FFC14D"), ("Ocio", "#3DDC97")],
                                  "#6B46E5", "#2FA7D8", color_etiqueta="#C5B2FF", grado=("#7FA3FF", "#D1A2FF"),
                                  acento_halo="#7B61FF")),
            (4.0, escena_telefono(str(CAPTURAS / "captura_seguridad.png"), "SEGURIDAD", "Privacidad", "activada.",
                                  "Bloqueo de rastreadores, HTTPS y DNT/GPC desde el primer clic.",
                                  [("44 rastreadores", "#3DDC97"), ("HTTPS", "#7C9DFF"), ("DNT + GPC", "#C4A7FF")],
                                  "#1C9B7A", "#3566F0", color_etiqueta="#6FE3BE", grado=("#5DE0C2", "#7EA8FF"),
                                  acento_halo="#2BC7A0")),
            (4.0, escena_cta("#2E5BEA", "#7B46F0")),
        ],
    },
    {
        "archivo": "short-2-modo-privado.mp4",
        "titulo": "Modo privado en Navegador Móvil: navega sin dejar rastro",
        "descripcion": "Así funciona el modo privado de Navegador Móvil: sin historial, sin cookies al cerrar y con "
                       "bloqueo de rastreadores. Gratis para PC e iPhone.\n\n"
                       "https://navegador-movil.beacon.host\n\n#ModoPrivado #Privacidad #NavegadorMovil #Navegador",
        "tono": 1.12,
        "escenas": [
            (2.4, escena_gancho("MODO PRIVADO", "Navega sin", "dejar rastro.", "Lo que ves en una pestaña privada se queda ahí.",
                                "#6B46E5", "#B24DFF", grado=("#A990FF", "#E0A9FF"))),
            (4.4, escena_telefono(str(CAPTURAS / "captura_privada.png"), "MODO PRIVADO", "Sin rastro.", "Solo tuyo.",
                                  "Sin historial. Las cookies y los datos se borran al cerrar la pestaña.",
                                  [("Sin historial", "#C4A7FF"), ("Cookies temporales", "#C4A7FF"), ("Se borra al cerrar", "#7C9DFF")],
                                  "#6B46E5", "#B24DFF", color_etiqueta="#D5C4FF", grado=("#A990FF", "#E0A9FF"),
                                  acento_halo="#8C63FF")),
            (4.4, escena_telefono(str(CAPTURAS / "captura_seguridad.png"), "PRIVACIDAD", "Protegido", "de verdad.",
                                  "Además: bloqueo de rastreadores, HTTPS obligatorio y Do Not Track.",
                                  [("44 rastreadores", "#3DDC97"), ("HTTPS obligatorio", "#7C9DFF"), ("DNT + GPC", "#C4A7FF")],
                                  "#1C9B7A", "#3566F0", color_etiqueta="#6FE3BE", grado=("#5DE0C2", "#7EA8FF"),
                                  acento_halo="#2BC7A0")),
            (3.9, escena_cta("#6B46E5", "#2E5BEA", grado=("#C0A5FF", "#8FB2FF"))),
        ],
    },
    {
        "archivo": "short-3-37-apps.mp4",
        "titulo": "37 apps en un solo navegador: Navegador Móvil",
        "descripcion": "Google, WhatsApp, YouTube, Instagram, Mercado Libre y muchas más: 37 apps en 9 categorías "
                       "dentro de Navegador Móvil. Fija tus favoritas en Mis apps.\n\n"
                       "https://navegador-movil.beacon.host\n\n#Apps #NavegadorMovil #Navegador #Productividad",
        "tono": 0.94,
        "escenas": [
            (2.4, escena_gancho("37 APPS · 9 CATEGORÍAS", "37 apps.", "Un solo sitio.", "Tus webs de siempre, ordenadas y a un clic.",
                                "#6B46E5", "#2FA7D8", grado=("#7FA3FF", "#D1A2FF"))),
            (4.4, escena_telefono(str(CAPTURAS / "captura_apps.png"), "CATÁLOGO DE APPS", "37 apps.", "9 categorías.",
                                  "Google, WhatsApp, YouTube, Instagram, Mercado Libre, Gmail y más.",
                                  [("Buscadores", "#7C9DFF"), ("Redes", "#FF6B9E"), ("Compras", "#FFC14D"), ("Ocio", "#3DDC97")],
                                  "#6B46E5", "#2FA7D8", color_etiqueta="#C5B2FF", grado=("#7FA3FF", "#D1A2FF"),
                                  acento_halo="#7B61FF")),
            (4.0, escena_telefono(str(CAPTURAS / "captura_inicio.png"), "TU NAVEGADOR", "Y además,", "más rápido.",
                                  "Buscador inteligente, modo privado y tus favoritas siempre a mano.",
                                  [("6 buscadores", "#7C9DFF"), ("Modo privado", "#C4A7FF"), ("Anti-rastreadores", "#3DDC97")],
                                  "#3566F0", "#6B46E5")),
            (3.9, escena_cta("#6B46E5", "#2F74D8", grado=("#7FA3FF", "#D1A2FF"))),
        ],
    },
]


def preparar_linea_tiempo(escenas: list) -> tuple[list, list]:
    inicios, total = [], 0.0
    for duracion, _ in escenas:
        inicios.append(total)
        total += duracion
    return inicios, total


def renderizar_short(short: dict, salida_mp4: Path) -> None:
    escenas = short["escenas"]
    inicios, total = preparar_linea_tiempo(escenas)

    def render_escena(indice: int, t_local: float, t_global: float) -> QImage:
        img = QImage(W, H, QImage.Format.Format_ARGB32_Premultiplied)
        img.fill(QColor("#070B14"))
        p = QPainter(img)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        escenas[indice][1](p, t_local)
        p.end()
        return img

    def cuadro_en(t: float) -> QImage:
        indice = len(escenas) - 1
        for i in range(len(escenas)):
            if inicios[i] <= t < inicios[i] + escenas[i][0]:
                indice = i
                break
        t_local = t - inicios[indice]
        actual = render_escena(indice, t_local, t)
        if indice > 0 and t_local < FADE:
            anterior = render_escena(indice - 1, escenas[indice - 1][0], t)
            mezcla = ease_in_out(t_local / FADE)
            final = QImage(anterior)
            p = QPainter(final)
            p.setOpacity(mezcla)
            p.drawImage(0, 0, actual)
            p.end()
            actual = final
        if t < 0.4:
            p = QPainter(actual)
            p.fillRect(0, 0, W, H, QColor(0, 0, 0, int(255 * (1 - ease_in_out(t / 0.4)))))
            p.end()
        if t > total - 0.65:
            p = QPainter(actual)
            p.fillRect(0, 0, W, H, QColor(0, 0, 0, int(255 * ease_in_out((t - (total - 0.65)) / 0.65))))
            p.end()
        return actual

    import imageio_ffmpeg
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "audio.wav"
        generar_audio(wav, total, short.get("tono", 1.0))
        cmd = [
            ffmpeg, "-y", "-loglevel", "error",
            "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
            "-i", str(wav),
            "-c:v", "libx264", "-preset", "medium", "-crf", "23", "-pix_fmt", "yuv420p",
            "-profile:v", "high", "-level", "4.1", "-movflags", "+faststart",
            "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", "48000",
            "-c:a", "aac", "-b:a", "128k", "-shortest", str(salida_mp4),
        ]
        proceso = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        n_cuadros = int(round(total * FPS))
        for i in range(n_cuadros):
            cuadro = cuadro_en(i / FPS).convertToFormat(QImage.Format.Format_RGBA8888)
            proceso.stdin.write(bytes(cuadro.constBits()))
        proceso.stdin.close()
        codigo = proceso.wait()
        if codigo != 0:
            raise RuntimeError(f"ffmpeg falló con {codigo} al generar {salida_mp4}")
    print(f"{salida_mp4.name}: {total:.1f}s, {salida_mp4.stat().st_size / 1048576:.2f} MB")


def generar_audio(ruta: Path, dur: float, factor: float = 1.0) -> None:
    sr = 44100
    n = int(dur * sr)
    izq = [0.0] * n
    der = [0.0] * n
    dos_pi = 2.0 * math.pi
    acordes = [
        (130.81, [261.63, 329.63, 392.00]),
        (110.00, [220.00, 261.63, 329.63]),
        (87.31, [174.61, 220.00, 261.63]),
        (98.00, [196.00, 246.94, 293.66]),
    ]

    def sumar(i: int, l: float, r: float) -> None:
        if 0 <= i < n:
            izq[i] += l
            der[i] += r

    for indice in range(int(dur // 4) + 1):
        inicio = max(0.0, indice * 4.0 - 0.12)
        raiz, notas = acordes[indice % len(acordes)]
        raiz *= factor
        notas = [x * factor for x in notas]
        fin = min(dur, inicio + 4.15)
        i0, i1 = int(inicio * sr), int(fin * sr)
        for freq in notas:
            for det in (-0.22, 0.22):
                f = freq + det
                fase = (indice * 1.3 + freq) % dos_pi
                for i in range(i0, i1):
                    t = (i - i0) / sr
                    d = (i1 - i0) / sr
                    env = min(1.0, t / 0.5) * min(1.0, (d - t) / 0.8)
                    onda = math.sin(dos_pi * f * t + fase) + 0.26 * math.sin(dos_pi * f * 2 * t + 0.4)
                    v = 0.030 * env * onda
                    pan = 0.5 + 0.24 * det
                    sumar(i, v * (1 - pan), v * pan)
        for i in range(i0, i1):
            t = (i - i0) / sr
            d = (i1 - i0) / sr
            env = min(1.0, t / 0.12) * min(1.0, (d - t) / 0.4)
            v = 0.060 * env * math.sin(dos_pi * raiz * t)
            sumar(i, v, v)
        secuencia = [notas[0] * 2, notas[1] * 2, notas[2] * 2, notas[1] * 2,
                     notas[0] * 2, notas[2] * 2, notas[1] * 2, notas[2] * 2]
        for paso in range(11):
            ini = indice * 4.0 + 0.12 + paso * 0.36
            if ini > dur - 0.6:
                continue
            f = secuencia[paso % len(secuencia)]
            j0, j1 = int(ini * sr), min(n, int((ini + 0.65) * sr))
            pan = 0.36 if paso % 2 == 0 else 0.64
            for i in range(j0, j1):
                t = (i - j0) / sr
                env = math.exp(-t * 6.5) * min(1.0, t / 0.008)
                v = 0.055 * env * (math.sin(dos_pi * f * t) + 0.24 * math.sin(dos_pi * f * 2 * t))
                sumar(i, v * (1 - pan), v * pan)
                for ret, fac in ((0.24, 0.3), (0.48, 0.14)):
                    k = i + int(ret * sr)
                    if k < n:
                        sumar(k, v * (1 - pan) * fac, v * pan * fac)
    for i in range(n):
        t = i / sr
        env = 1.0
        if t < 0.6:
            env *= t / 0.6
        if t > dur - 1.0:
            env *= max(0.0, (dur - t) / 1.0)
        izq[i] *= env
        der[i] *= env
    pico = max(max(abs(v) for v in izq), max(abs(v) for v in der), 1e-9)
    escala = 0.82 / pico
    with wave.open(str(ruta), "wb") as wav:
        wav.setnchannels(2)
        wav.setsampwidth(2)
        wav.setframerate(sr)
        datos = bytearray()
        for l, r in zip(izq, der):
            datos += struct.pack("<hh", int(clamp(l * escala * 0.72, -1, 1) * 32767),
                                 int(clamp(r * escala * 0.72, -1, 1) * 32767))
        wav.writeframes(bytes(datos))


def main() -> int:
    SALIDA.mkdir(parents=True, exist_ok=True)
    preview = "--preview" in sys.argv
    for numero, short in enumerate(SHORTS, start=1):
        if preview:
            # Un fotograma por escena, en el centro de cada una.
            inicios, total = preparar_linea_tiempo(short["escenas"])
            for i, (dur, _) in enumerate(short["escenas"]):
                t_local = min(dur - 0.7, 1.8)
                # Reproducimos la lógica de renderizado de escena para la vista previa.
                escena_fn = short["escenas"][i][1]
                img = QImage(W, H, QImage.Format.Format_ARGB32_Premultiplied)
                img.fill(QColor("#070B14"))
                p = QPainter(img)
                p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
                p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
                p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
                escena_fn(p, t_local)
                p.end()
                ruta = SALIDA / f"vista_short{numero}_escena{i + 1}.png"
                img.save(str(ruta), "PNG")
                print("Vista previa:", ruta.name)
        else:
            renderizar_short(short, SALIDA / short["archivo"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
