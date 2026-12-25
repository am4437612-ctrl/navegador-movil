#!/usr/bin/env python3
"""Genera más vídeos para YouTube: recorrido por la web, tutorial de descarga
y dos Shorts nuevos promocionando la web oficial.

Requiere PySide6, imageio-ffmpeg y qrcode (ver README de Promocion).
Uso:
    NavegadorMovil\\.venv\\Scripts\\python.exe Promocion\\herramientas\\generar_mas_videos.py
    ... --preview
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

if sys.platform == "win32":
    os.environ.setdefault("QT_QPA_PLATFORM", "windows")

RAIZ = Path(__file__).resolve().parents[2]
HER = Path(__file__).resolve().parent
if str(HER) not in sys.path:
    sys.path.insert(0, str(HER))

import generar_anuncio as base  # noqa: E402
import generar_shorts as sh  # noqa: E402
from PySide6.QtCore import QPointF, QRectF, Qt  # noqa: E402
from PySide6.QtGui import QColor, QImage, QLinearGradient, QPainter, QPainterPath, QPen, QRadialGradient  # noqa: E402

SALIDA_H = RAIZ / "Promocion"
SALIDA_S = RAIZ / "Promocion" / "shorts"
CAPTURAS = RAIZ / "NavegadorMovil" / "docs"
WEB_DOCS = RAIZ / "SitioWeb" / "docs"
WEB = "navegador-movil.beacon.host"

W, HH = base.W, base.H
FADE = 0.55


def dibujar_navegador(p: QPainter, x: float, y: float, w: float, h: float, ruta: str, alfa: float) -> None:
    if alfa <= 0.01:
        return
    p.save()
    p.setOpacity(alfa)
    # Sombra.
    p.setPen(Qt.PenStyle.NoPen)
    for i in range(10):
        p.setBrush(QColor(0, 0, 0, int(52 * (1 - i / 10) ** 2)))
        p.drawRoundedRect(QRectF(x - i * 2, y + 16 - i * 1.3, w + i * 4, h + i * 4), 22 + i, 22 + i)
    p.setPen(QPen(QColor(255, 255, 255, 42), 1.2))
    p.setBrush(QColor("#101827"))
    p.drawRoundedRect(QRectF(x, y, w, h), 22, 22)
    # Barra superior.
    barra = QPainterPath()
    barra.addRoundedRect(QRectF(x, y, w, 38), 22, 22)
    barra.addRect(QRectF(x, y + 20, w, 18))
    p.save()
    p.setClipPath(barra)
    p.fillRect(QRectF(x, y, w, 38), QColor("#1A2438"))
    p.restore()
    for i, c in enumerate(("#FF6B6B", "#FFC14D", "#3DDC97")):
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(c))
        p.drawEllipse(QPointF(x + 22 + i * 18, y + 19), 5.0, 5.0)
    p.setPen(QPen(QColor(255, 255, 255, 26), 1))
    p.setBrush(QColor(255, 255, 255, 12))
    p.drawRoundedRect(QRectF(x + 92, y + 9, w - 170, 20), 10, 10)
    base.texto(p, x + 106, y + 9, w - 190, 20, WEB, 12, base.MEDIUM, "#C7D4EC",
               Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
    # Captura.
    captura = base.imagen(ruta)
    cw, ch = w - 4, h - 40
    contenido = QPainterPath()
    contenido.addRoundedRect(QRectF(x + 2, y + 38, cw, ch), 18, 18)
    p.save()
    p.setClipPath(contenido)
    alto_fuente = round(captura.width() * ch / cw)
    recorte = captura.copy(0, 0, captura.width(), min(captura.height(), alto_fuente))
    p.drawImage(QRectF(x + 2, y + 38, cw, ch), recorte.scaled(cw, ch, Qt.AspectRatioMode.IgnoreAspectRatio,
                                                              Qt.TransformationMode.SmoothTransformation))
    # Degradado inferior para que la captura se funda con el fondo.
    suave = QLinearGradient(x + 2, y + h - 90, x + 2, y + h)
    suave.setColorAt(0.0, QColor(7, 11, 20, 0))
    suave.setColorAt(1.0, QColor(7, 11, 20, 105))
    p.fillRect(QRectF(x + 2, y + h - 90, cw, 88), suave)
    p.restore()
    p.restore()


def escena_portada(etiqueta: str, linea1: str, linea2: str, subtitulo: str, pills: list[tuple[str, str | None]],
                   acento_a: str = "#2E5BEA", acento_b: str = "#8B4DFF", grado=("#93B2FF", "#D8B8FF"),
                   color_etiq: str = "#93B2FF", pie: str | None = None) -> callable:
    def escena(p: QPainter, t: float) -> None:
        base.fondo(p, t, acento_a, acento_b)
        p.setBrush(Qt.BrushStyle.NoBrush)
        for radio, alfa in ((260, 25), (360, 17), (500, 9)):
            p.setPen(QPen(QColor(255, 255, 255, alfa), 1.2))
            p.drawEllipse(QPointF(W / 2, 330), radio + 10 * math.sin(t * 0.45), radio * 0.55)
        a_logo = base.progreso(t, 0.0, 0.7)
        if a_logo > 0.01:
            p.save()
            p.setOpacity(a_logo)
            p.drawImage(QRectF(W / 2 - 62, 58 + (1 - a_logo) * 16, 124, 124), base.logo_render(248))
            p.restore()
        a_lab = base.progreso(t, 0.25, 0.5)
        if a_lab > 0.01:
            p.save()
            p.setOpacity(a_lab)
            base.texto(p, 0, 208, W, 30, etiqueta, 18, base.BOLD, color_etiq,
                       Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop, espaciado=2.8)
            p.restore()
        a1 = base.progreso(t, 0.35, 0.6)
        if a1 > 0.01:
            p.save()
            p.setOpacity(a1)
            base.texto(p, 40, 248 + (1 - a1) * 22, W - 80, 86, linea1, 68, base.BLACK, "#FFFFFF",
                       Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
            base.texto_degradado(p, 40, 330 + (1 - a1) * 22, W - 80, 86, linea2, 68, base.BLACK, grado[0], grado[1],
                                 Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
            p.restore()
        a2 = base.progreso(t, 0.6, 0.6)
        if a2 > 0.01:
            p.save()
            p.setOpacity(a2)
            base.texto(p, 80, 444, W - 160, 68, subtitulo, 25, base.MEDIUM, "#C3CFE6",
                       Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop | Qt.TextFlag.TextWordWrap)
            p.restore()
        a3 = base.progreso(t, 0.85, 0.6)
        base.fila_pildoras(p, 0, 560, pills, tam=20, alfa=a3, centrado_en=W / 2)
        if pie:
            a4 = base.progreso(t, 1.05, 0.6)
            if a4 > 0.01:
                p.save()
                p.setOpacity(a4)
                base.texto(p, 60, 650, W - 120, 30, pie, 18, base.MEDIUM, "#8494B2",
                           Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop, espaciado=1.0)
                p.restore()

    return escena


def escena_web_paso(ruta: str, etiqueta: str, linea1: str, linea2: str, subtitulo: str, bullets: list[tuple[str, str]],
                    lado_derecha: bool = True, acento_a: str = "#2E5BEA", acento_b: str = "#6B46E5",
                    color_etiq: str = "#8FB1FF", grado=("#8FB2FF", "#D8B8FF"), halo_c: str = "#4F7DFF") -> callable:
    def escena(p: QPainter, t: float) -> None:
        base.fondo(p, t, acento_a, acento_b)
        bx = 662 if lado_derecha else 58
        bw, bh, by = 566, 438, 132
        tx = 68 if lado_derecha else 678
        tw = 532
        pr = base.progreso(t, 0.05, 0.7)
        base.halo_telefono(p, bx + bw / 2, by + bh / 2, halo_c, 370, pr * 0.95)
        desplazamiento = (1 - pr) * (46 if lado_derecha else -46)
        dibujar_navegador(p, bx + desplazamiento, by, bw, bh, ruta, pr)

        a_lab = base.progreso(t, 0.12, 0.45)
        if a_lab > 0.01:
            p.save()
            p.setOpacity(a_lab)
            base.texto(p, tx, 126, tw, 28, etiqueta, 17, base.BOLD, color_etiq, espaciado=2.2)
            p.restore()
        a1 = base.progreso(t, 0.18, 0.55)
        if a1 > 0.01:
            p.save()
            p.setOpacity(a1)
            base.texto(p, tx - 4, 164 + (1 - a1) * 18, tw + 20, 78, linea1, 60, base.BLACK, "#FFFFFF")
            base.texto_degradado(p, tx - 4, 238 + (1 - a1) * 18, tw + 20, 78, linea2, 60, base.BLACK, grado[0], grado[1])
            p.restore()
        a2 = base.progreso(t, 0.38, 0.55)
        if a2 > 0.01:
            p.save()
            p.setOpacity(a2)
            base.texto(p, tx, 330, tw, 82, subtitulo, 23, base.MEDIUM, "#C5D1E7",
                       wrap=True)
            p.restore()
        base.dibujar_vinetas(p, tx, 424, bullets, t, retardo=0.48, tam=22, paso=47, acento=halo_c)

    return escena


def escena_paso_telefono(etiqueta: str, linea1: str, linea2: str, subtitulo: str, bullets: list[tuple[str, str]],
                         acento_a: str, acento_b: str, color_etiq: str, grado, halo_c: str) -> callable:
    def escena(p: QPainter, t: float) -> None:
        base.fondo(p, t, acento_a, acento_b)
        pr_phone = base.progreso(t, 0.05, 0.7)
        flotar = math.sin(t * 1.1) * 6.0
        base.halo_telefono(p, 955, 365, halo_c, 350, pr_phone)
        base.dibujar_telefono(p, str(CAPTURAS / "captura_inicio.png"), 955 + (1 - pr_phone) * 50, 63, 590,
                              flotar=flotar, alfa=pr_phone)
        a_lab = base.progreso(t, 0.12, 0.45)
        if a_lab > 0.01:
            p.save()
            p.setOpacity(a_lab)
            base.texto(p, 74, 126, 560, 28, etiqueta, 17, base.BOLD, color_etiq, espaciado=2.2)
            p.restore()
        a1 = base.progreso(t, 0.18, 0.55)
        if a1 > 0.01:
            p.save()
            p.setOpacity(a1)
            base.texto(p, 70, 164 + (1 - a1) * 18, 600, 78, linea1, 60, base.BLACK, "#FFFFFF")
            base.texto_degradado(p, 70, 238 + (1 - a1) * 18, 600, 78, linea2, 60, base.BLACK, grado[0], grado[1])
            p.restore()
        a2 = base.progreso(t, 0.38, 0.55)
        if a2 > 0.01:
            p.save()
            p.setOpacity(a2)
            base.texto(p, 74, 330, 560, 82, subtitulo, 23, base.MEDIUM, "#C5D1E7", wrap=True)
            p.restore()
        base.dibujar_vinetas(p, 74, 424, bullets, t, retardo=0.48, tam=22, paso=47, acento=halo_c)

    return escena


def escena_cta_web(linea1: str, linea2: str, grado=("#8FB2FF", "#D8B8FF"),
                   acento_a: str = "#2E5BEA", acento_b: str = "#7B46F0") -> callable:
    def escena(p: QPainter, t: float) -> None:
        base.fondo(p, t, acento_a, acento_b)
        a_logo = base.progreso(t, 0.0, 0.55)
        if a_logo > 0.01:
            p.save()
            p.setOpacity(a_logo)
            p.drawImage(QRectF(78, 78, 76, 76), base.logo_render(152))
            base.texto(p, 170, 88, 520, 44, "Navegador Móvil", 34, base.BOLD, "#FFFFFF")
            base.texto(p, 172, 130, 520, 28, "Tu navegador, simple y rápido.", 19, base.MEDIUM, "#AAB9D7")
            p.restore()
        a1 = base.progreso(t, 0.12, 0.6)
        if a1 > 0.01:
            p.save()
            p.setOpacity(a1)
            base.texto(p, 74, 214 + (1 - a1) * 22, 680, 84, linea1, 66, base.BLACK, "#FFFFFF")
            base.texto_degradado(p, 74, 292 + (1 - a1) * 22, 680, 84, linea2, 66, base.BLACK, grado[0], grado[1])
            p.restore()
        a_url = base.progreso(t, 0.35, 0.6)
        if a_url > 0.01:
            p.save()
            p.setOpacity(a_url)
            rect = QRectF(76, 394 + (1 - a_url) * 18, 640, 82)
            p.setPen(QPen(QColor(255, 255, 255, 46), 1.4))
            p.setBrush(QColor(255, 255, 255, 22))
            p.drawRoundedRect(rect, 20, 20)
            p.setPen(QPen(QColor("#9DB7FF"), 2.1))
            p.setBrush(Qt.BrushStyle.NoBrush)
            cx, cy = rect.left() + 42, rect.center().y()
            p.drawEllipse(QPointF(cx, cy), 12, 12)
            p.drawEllipse(QPointF(cx, cy), 5.5, 12)
            p.drawLine(QPointF(cx - 12, cy), QPointF(cx + 12, cy))
            base.texto(p, rect.left() + 72, rect.top(), rect.width() - 90, rect.height(), WEB, 36, base.BOLD, "#FFFFFF",
                       Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
            p.restore()
        a3 = base.progreso(t, 0.6, 0.55)
        if a3 > 0.01:
            p.save()
            p.setOpacity(a3)
            base.texto(p, 78, 494, 620, 34, "Visítala y descarga la app gratis. Sin registro.", 23, base.MEDIUM, "#C5D1E7")
            p.restore()
        a_p = base.progreso(t, 0.8, 0.55)
        base.fila_pildoras(p, 76, 548, [("Buscador", "#7C9DFF"), ("37 apps", "#FF6B9E"), ("Seguridad", "#3DDC97"),
                                        ("Gratis", "#FFC14D")], tam=18, alfa=a_p)
        # Tarjeta QR a la derecha.
        a_qr = base.progreso(t, 0.4, 0.65)
        if a_qr > 0.01:
            p.save()
            p.setOpacity(a_qr)
            qt = 230
            qx, qy = 884, 150 + (1 - a_qr) * 18
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(0, 0, 0, 80))
            p.drawRoundedRect(QRectF(qx + 3, qy + 9, qt, qt), 24, 24)
            p.setPen(QPen(QColor(255, 255, 255, 70), 1.2))
            p.setBrush(QColor("#FFFFFF"))
            p.drawRoundedRect(QRectF(qx, qy, qt, qt), 24, 24)
            p.drawImage(QRectF(qx + 17, qy + 17, qt - 34, qt - 34), base.qr_render(360))
            base.texto(p, qx - 30, qy + qt + 24, qt + 60, 38, "Escanea para abrir", 25, base.BOLD, "#FFFFFF",
                       Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
            base.texto(p, qx - 60, qy + qt + 64, qt + 120, 30, "PC · iPhone · Tableta", 19, base.MEDIUM, "#B7C6E2",
                       Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
            p.restore()

    return escena


# --------------------------------------------------------------------------- #
# Render horizontal
# --------------------------------------------------------------------------- #

import math  # noqa: E402


def render_horizontal(nombre: str, escenas: list[tuple[float, callable]], tono: float, salida: Path) -> None:
    import imageio_ffmpeg
    inicios, total = [], 0.0
    for dur, _ in escenas:
        inicios.append(total)
        total += dur

    def render_escena(indice: int, t_local: float) -> QImage:
        img = QImage(W, HH, QImage.Format.Format_ARGB32_Premultiplied)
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
        actual = render_escena(indice, t_local)
        if indice > 0 and t_local < FADE:
            anterior = render_escena(indice - 1, escenas[indice - 1][0])
            mezcla = base.ease_in_out(t_local / FADE)
            final = QImage(anterior)
            p = QPainter(final)
            p.setOpacity(mezcla)
            p.drawImage(0, 0, actual)
            p.end()
            actual = final
        if t < 0.45:
            p = QPainter(actual)
            p.fillRect(0, 0, W, HH, QColor(0, 0, 0, int(255 * (1 - base.ease_in_out(t / 0.45)))))
            p.end()
        if t > total - 0.75:
            p = QPainter(actual)
            p.fillRect(0, 0, W, HH, QColor(0, 0, 0, int(255 * base.ease_in_out((t - (total - 0.75)) / 0.75))))
            p.end()
        return actual

    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "audio.wav"
        sh.generar_audio(wav, total, tono)
        cmd = [
            ffmpeg, "-y", "-loglevel", "error",
            "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{HH}", "-r", str(base.FPS), "-i", "-",
            "-i", str(wav),
            "-c:v", "libx264", "-preset", "medium", "-crf", "22", "-pix_fmt", "yuv420p",
            "-profile:v", "high", "-level", "4.0", "-movflags", "+faststart",
            "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", "48000",
            "-c:a", "aac", "-b:a", "128k", "-shortest", str(salida),
        ]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        for i in range(int(round(total * base.FPS))):
            cuadro = cuadro_en(i / base.FPS).convertToFormat(QImage.Format.Format_RGBA8888)
            proc.stdin.write(bytes(cuadro.constBits()))
        proc.stdin.close()
        if proc.wait() != 0:
            raise RuntimeError(f"ffmpeg falló al generar {salida}")
    print(f"{nombre}: {total:.1f}s, {salida.stat().st_size / 1048576:.2f} MB")


TOUR_WEB = [
    (3.0, escena_portada("WEB OFICIAL", "Tu navegador,", "ahora en la web.",
                         "Buscador, 37 apps y comprobador de rastreadores en navegador-movil.beacon.host.",
                         [("Buscador", "#7C9DFF"), ("37 apps", "#FF6B9E"), ("Seguridad", "#3DDC97"), ("Gratis", "#FFC14D")],
                         pie="RECORRIDO POR NAVEGADOR-MOVIL.BEACON.HOST")),
    (4.8, escena_web_paso(str(WEB_DOCS / "portada_escritorio.png"), "BUSCADOR", "Busca o escribe", "una dirección.",
                          "Seis motores y detección de dominios, URLs y rutas locales.",
                          [("6 buscadores a elegir", ""), ("Abre el resultado en una pestaña nueva", ""),
                           ("No guarda tus búsquedas", "")], lado_derecha=True)),
    (4.8, escena_web_paso(str(WEB_DOCS / "apps_escritorio.png"), "LANZADOR DE APPS", "37 apps.", "Un solo clic.",
                          "Filtra por categoría, busca por nombre y fija tus favoritas en Mis apps.",
                          [("9 categorías y buscador", ""), ("Mis apps se recuerda en tu navegador", ""),
                           ("Enlaces reales a cada servicio", "")], lado_derecha=False,
                          acento_a="#6B46E5", acento_b="#2FA7D8", color_etiq="#C5B2FF",
                          grado=("#7FA3FF", "#D1A2FF"), halo_c="#7B61FF")),
    (4.8, escena_web_paso(str(WEB_DOCS / "seguridad_escritorio.png"), "SEGURIDAD", "Comprueba", "un dominio.",
                          "Descubre si está entre los 44 rastreadores o en tu lista personalizada.",
                          [("Comprobación en tu navegador", ""), ("Añade dominios a tu lista", ""),
                           ("Sin enviar datos a un servidor", "")], lado_derecha=True,
                          acento_a="#1C9B7A", acento_b="#3566F0", color_etiq="#6FE3BE",
                          grado=("#5DE0C2", "#7EA8FF"), halo_c="#2BC7A0")),
    (4.8, escena_web_paso(str(WEB_DOCS / "descargas_escritorio.png"), "DESCARGAS", "Gratis para", "PC e iPhone.",
                          "Instalador para Windows y proyecto Xcode listo para firmar.",
                          [("PC 1.2.0 · Windows 10/11", ""), ("iPhone 1.2.0 · Swift y Xcode", ""),
                           ("Sin registro ni telemetría", "")], lado_derecha=False,
                          acento_a="#2E5BEA", acento_b="#6B46E5")),
    (4.2, escena_cta_web("Visítala ahora.", "Gratis, sin registro.")),
]

TUTORIAL = [
    (3.0, escena_portada("TUTORIAL RÁPIDO", "Descarga Navegador", "Móvil gratis.",
                         "PC e iPhone, en tres pasos. Sin registro ni cuentas.",
                         [("PC 1.2.0", "#7C9DFF"), ("iPhone 1.2.0", "#C4A7FF"), ("En español", "#FFC14D")],
                         pie="GUÍA COMPLETA EN 20 SEGUNDOS")),
    (4.8, escena_web_paso(str(WEB_DOCS / "portada_escritorio.png"), "PASO 1 · ENTRA EN LA WEB", "Abre la web", "oficial.",
                          "Escribe navegador-movil.beacon.host en tu navegador.",
                          [("Funciona en PC, iPhone y tableta", ""), ("Sin registro ni cuentas", ""),
                           ("Carga rápida y sin anuncios", "")], lado_derecha=True)),
    (4.8, escena_web_paso(str(WEB_DOCS / "descargas_escritorio.png"), "PASO 2 · ELIGE TU VERSIÓN", "Descarga", "tu versión.",
                          "Windows o proyecto Xcode para iPhone, según lo que necesites.",
                          [("PC: instalador o versión portable", ""), ("iPhone: fuente y proyecto Xcode", ""),
                           ("Gratis para siempre", "")], lado_derecha=False,
                          acento_a="#6B46E5", acento_b="#2FA7D8", color_etiq="#C5B2FF",
                          grado=("#7FA3FF", "#D1A2FF"), halo_c="#7B61FF")),
    (4.8, escena_paso_telefono("PASO 3 · INSTALA Y NAVEGA", "Empieza", "a navegar.",
                              "Buscador, 37 apps, modo privado y bloqueo de rastreadores.",
                              [("Windows: abre el instalador", ""), ("iPhone: compila y firma en Xcode", ""),
                               ("Tus datos se quedan en tu dispositivo", "")],
                              "#2E5BEA", "#6B46E5", "#8FB1FF", ("#8FB2FF", "#D8B8FF"), "#4F7DFF")),
    (4.2, escena_cta_web("Pruébalo gratis.", "En PC y en iPhone.")),
]

SHORT_WEB = {
    "archivo": "short-4-web-oficial.mp4",
    "titulo": "La web oficial de Navegador Móvil: buscador, 37 apps y seguridad",
    "descripcion": "Descubre navegador-movil.beacon.host: busca en la web, abre tus 37 apps favoritas, "
                   "comprueba dominios rastreadores y descarga Navegador Móvil gratis.\n\n"
                   "https://navegador-movil.beacon.host\n\n#NavegadorMovil #Navegador #Web #Privacidad #Shorts",
    "tono": 1.05,
    "escenas": [
        (2.4, sh.escena_gancho("WEB OFICIAL", "Navega, busca", "y descarga.", "La web oficial de Navegador Móvil.",
                                "#2E5BEA", "#7B46F0", grado=("#93B2FF", "#D8B8FF"))),
        (4.0, sh.escena_telefono(str(WEB_DOCS / "portada_movil.png"), "WEB OFICIAL", "Buscador y", "37 apps.",
                                  "Sin instalar nada: funciona en tu navegador.",
                                  [("6 buscadores", "#7C9DFF"), ("37 apps", "#FF6B9E"), ("Anti-rastreadores", "#3DDC97")],
                                  "#2E5BEA", "#6B46E5", grado=("#8FB2FF", "#D8B8FF"), acento_halo="#4F7DFF")),
        (4.0, sh.escena_telefono(str(WEB_DOCS / "apps_movil.png"), "LANZADOR DE APPS", "Filtra, elige", "y abre.",
                                  "Busca por categoría y fija tus favoritas en Mis apps.",
                                  [("Buscadores", "#7C9DFF"), ("Redes", "#FF6B9E"), ("Compras", "#FFC14D")],
                                  "#6B46E5", "#2FA7D8", color_etiqueta="#C5B2FF", grado=("#7FA3FF", "#D1A2FF"),
                                  acento_halo="#7B61FF")),
        (4.0, sh.escena_telefono(str(WEB_DOCS / "seguridad_movil.png"), "SEGURIDAD", "Comprueba", "un dominio.",
                                  "44 rastreadores integrados y tu propia lista de bloqueo.",
                                  [("44 rastreadores", "#3DDC97"), ("Lista propia", "#C4A7FF"), ("En tu navegador", "#7C9DFF")],
                                  "#1C9B7A", "#3566F0", color_etiqueta="#6FE3BE", grado=("#5DE0C2", "#7EA8FF"),
                                  acento_halo="#2BC7A0")),
        (3.9, sh.escena_cta("#2E5BEA", "#7B46F0")),
    ],
}

SHORT_DESCARGA = {
    "archivo": "short-5-como-descargar.mp4",
    "titulo": "Cómo descargar Navegador Móvil gratis en PC e iPhone",
    "descripcion": "Descarga Navegador Móvil en 3 pasos: entra en navegador-movil.beacon.host, elige tu versión "
                   "para Windows o el proyecto Xcode para iPhone y empieza a navegar con privacidad.\n\n"
                   "https://navegador-movil.beacon.host\n\n#NavegadorMovil #Navegador #Descargar #PC #iPhone #Shorts",
    "tono": 0.88,
    "escenas": [
        (2.4, sh.escena_gancho("DESCARGA GRATIS", "En 3 pasos.", "Sin registro.", "Navegador Móvil para PC e iPhone.",
                                "#2E5BEA", "#6B46E5", grado=("#8FB2FF", "#D8B8FF"))),
        (4.0, sh.escena_telefono(str(WEB_DOCS / "portada_movil.png"), "PASO 1 · WEB OFICIAL", "Entra en", "la web.",
                                  "Abre navegador-movil.beacon.host en tu navegador.",
                                  [("Sin registro", "#3DDC97"), ("Sin cuentas", "#7C9DFF"), ("Sin anuncios", "#C4A7FF")],
                                  "#2E5BEA", "#6B46E5")),
        (4.0, sh.escena_telefono(str(CAPTURAS / "captura_inicio.png"), "PASO 2 · DESCARGA", "Elige tu", "versión.",
                                  "Windows 10/11 o proyecto Xcode para iPhone.",
                                  [("PC 1.2.0", "#7C9DFF"), ("iPhone 1.2.0", "#C4A7FF"), ("Gratis", "#3DDC97")],
                                  "#6B46E5", "#2FA7D8", color_etiqueta="#C5B2FF", grado=("#7FA3FF", "#D1A2FF"),
                                  acento_halo="#7B61FF")),
        (4.0, sh.escena_telefono(str(WEB_DOCS / "seguridad_movil.png"), "PASO 3 · EMPIEZA", "Privacidad", "activada.",
                                  "Navega con bloqueo de rastreadores desde el primer clic.",
                                  [("44 rastreadores", "#3DDC97"), ("HTTPS", "#7C9DFF"), ("Modo privado", "#C4A7FF")],
                                  "#1C9B7A", "#3566F0", color_etiqueta="#6FE3BE", grado=("#5DE0C2", "#7EA8FF"),
                                  acento_halo="#2BC7A0")),
        (3.9, sh.escena_cta("#6B46E5", "#2F74D8", grado=("#7FA3FF", "#D1A2FF"))),
    ],
}


def main() -> int:
    preview = "--preview" in sys.argv
    if preview:
        for nombre, escenas in (("tour", TOUR_WEB), ("tutorial", TUTORIAL)):
            for i, (dur, fn) in enumerate(escenas):
                img = QImage(W, HH, QImage.Format.Format_ARGB32_Premultiplied)
                img.fill(QColor("#070B14"))
                p = QPainter(img)
                p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
                p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
                p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
                fn(p, min(dur - 0.6, 2.0))
                p.end()
                ruta = SALIDA_H / f"vista_{nombre}_{i+1}.png"
                img.save(str(ruta), "PNG")
                print("Vista previa:", ruta.name)
        for short in (SHORT_WEB, SHORT_DESCARGA):
            for i, (dur, fn) in enumerate(short["escenas"]):
                img = QImage(sh.W, sh.H, QImage.Format.Format_ARGB32_Premultiplied)
                img.fill(QColor("#070B14"))
                p = QPainter(img)
                p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
                p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
                p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
                fn(p, min(dur - 0.6, 1.8))
                p.end()
                ruta = SALIDA_S / f"vista_{short['archivo'][:-4]}_{i+1}.png"
                img.save(str(ruta), "PNG")
                print("Vista previa:", ruta.name)
        return 0

    render_horizontal("tour-web", TOUR_WEB, 1.0, SALIDA_H / "tour-web-oficial.mp4")
    render_horizontal("tutorial-descarga", TUTORIAL, 1.08, SALIDA_H / "tutorial-descargar.mp4")
    sh.renderizar_short(SHORT_WEB, SALIDA_S / SHORT_WEB["archivo"])
    sh.renderizar_short(SHORT_DESCARGA, SALIDA_S / SHORT_DESCARGA["archivo"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
