#!/usr/bin/env python3
"""Genera el vídeo explicativo «Navegador Móvil: enfoque, cómo funciona y cómo probarlo».

El vídeo es horizontal 16:9 (1280×720, 30 fps) con narración sintetizada en español
(edge-tts, voz es-ES-AlvaroNeural) y música ambiental propia. Cada escena dura lo que
tarda su narración.

Requiere PySide6, imageio-ffmpeg, qrcode y edge-tts (ver README de Promocion).
Uso:
    NavegadorMovil\\.venv\\Scripts\\python.exe Promocion\\herramientas\\generar_explicativo.py
    ... --preview
"""
from __future__ import annotations

import asyncio
import math
import os
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

if sys.platform == "win32":
    os.environ.setdefault("QT_QPA_PLATFORM", "windows")

RAIZ = Path(__file__).resolve().parents[2]
HER = Path(__file__).resolve().parent
if str(HER) not in sys.path:
    sys.path.insert(0, str(HER))

import generar_anuncio as base  # noqa: E402
import generar_mas_videos as mas  # noqa: E402
import generar_shorts as sh  # noqa: E402
from PySide6.QtCore import QPointF, QRectF, Qt  # noqa: E402
from PySide6.QtGui import QColor, QImage, QLinearGradient, QPainter, QPen, QRadialGradient  # noqa: E402

CAPTURAS = RAIZ / "NavegadorMovil" / "docs"
SALIDA_H = RAIZ / "Promocion"
WEB = "navegador-movil.beacon.host"
W, HH = base.W, base.H
FPS = base.FPS
VOZ = "es-ES-AlvaroNeural"
RITMO = "+4%"


# --------------------------------------------------------------------------- #
# Escenas
# --------------------------------------------------------------------------- #

def escena_explica(etiqueta: str, t1: str, t2: str, intro: str, bullets: list[str],
                   acento_a: str = "#2E5BEA", acento_b: str = "#7B46F0",
                   color_etiq: str = "#8FB1FF", grado: tuple[str, str] = ("#8FB2FF", "#D8B8FF"),
                   color_halo: str = "#4F7DFF") -> callable:
    """Texto a la izquierda y tres tarjetas numeradas a la derecha."""
    def escena(p: QPainter, t: float) -> None:
        base.fondo(p, t, acento_a, acento_b)
        base.halo_telefono(p, 945, 372, color_halo, 370, 0.8)
        a_lab = base.progreso(t, 0.05, 0.45)
        if a_lab > 0.01:
            p.save()
            p.setOpacity(a_lab)
            base.texto(p, 74, 112, 560, 28, etiqueta, 17, base.BOLD, color_etiq, espaciado=2.2)
            p.restore()
        a1 = base.progreso(t, 0.12, 0.55)
        if a1 > 0.01:
            p.save()
            p.setOpacity(a1)
            base.texto(p, 70, 150 + (1 - a1) * 18, 575, 74, t1, 56, base.BLACK, "#FFFFFF")
            base.texto_degradado(p, 70, 218 + (1 - a1) * 18, 575, 74, t2, 56, base.BLACK, grado[0], grado[1])
            p.restore()
        a2 = base.progreso(t, 0.35, 0.55)
        if a2 > 0.01:
            p.save()
            p.setOpacity(a2)
            base.texto(p, 74, 312, 520, 110, intro, 23, base.MEDIUM, "#C5D1E7", wrap=True)
            p.restore()
        base.texto(p, 74, 606, 520, 30, "navegador-movil.beacon.host", 17, base.MEDIUM, "#7F8FB0")
        x, w = 660, 552
        y0, h, gap = 132, 132, 18
        for i, texto in enumerate(bullets[:3]):
            a = base.progreso(t, 0.42 + i * 0.22, 0.5)
            if a <= 0.01:
                continue
            p.save()
            p.setOpacity(a)
            y = y0 + i * (h + gap) + (1 - a) * 20
            p.setPen(QPen(QColor(255, 255, 255, 36), 1.3))
            p.setBrush(QColor(255, 255, 255, 16))
            p.drawRoundedRect(QRectF(x, y, w, h), 22, 22)
            cx, cy = x + 46, y + h / 2
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(color_halo))
            p.drawEllipse(QPointF(cx, cy), 20, 20)
            base.texto(p, cx - 20, cy - 20, 40, 40, str(i + 1), 20, base.BOLD, "#FFFFFF",
                       Qt.AlignmentFlag.AlignCenter)
            base.texto(p, x + 82, y + 20, w - 102, h - 40, texto, 22, base.MEDIUM, "#F2F5FC",
                       Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, wrap=True)
            p.restore()

    return escena


def escena_tarjetas(etiqueta: str, t1: str, t2: str, subtitulo: str,
                    tarjetas: list[tuple[str, str, str]], acento_a: str = "#2E5BEA",
                    acento_b: str = "#7B46F0", color_etiq: str = "#8FB1FF",
                    grado: tuple[str, str] = ("#8FB2FF", "#D8B8FF"),
                    colores: tuple[str, ...] | None = None) -> callable:
    """Título centrado y fila de tarjetas (3 o 4) con número, título y descripción."""
    paleta = list(colores or ["#7C9DFF", "#FF6B9E", "#3DDC97", "#FFC14D"])

    def escena(p: QPainter, t: float) -> None:
        base.fondo(p, t, acento_a, acento_b)
        a_lab = base.progreso(t, 0.05, 0.45)
        if a_lab > 0.01:
            p.save()
            p.setOpacity(a_lab)
            base.texto(p, 40, 58, W - 80, 28, etiqueta, 17, base.BOLD, color_etiq,
                       Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop, espaciado=2.2)
            p.restore()
        a1 = base.progreso(t, 0.1, 0.55)
        if a1 > 0.01:
            p.save()
            p.setOpacity(a1)
            y = 90 + (1 - a1) * 16
            if t2:
                base.texto(p, 40, y, W - 80, 68, t1, 56, base.BLACK, "#FFFFFF",
                           Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
                base.texto_degradado(p, 40, y + 62, W - 80, 68, t2, 56, base.BLACK, grado[0], grado[1],
                                     Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
            else:
                base.texto(p, 40, y + 30, W - 80, 68, t1, 56, base.BLACK, "#FFFFFF",
                           Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
            p.restore()
        a2 = base.progreso(t, 0.3, 0.55)
        if a2 > 0.01:
            p.save()
            p.setOpacity(a2)
            base.texto(p, 120, 236, W - 240, 62, subtitulo, 22, base.MEDIUM, "#C5D1E7",
                       Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop, wrap=True)
            p.restore()
        n = len(tarjetas)
        gap = 18 if n >= 4 else 24
        ancho = (W - 146 - gap * (n - 1)) / n
        y0, h = 318, 280
        for i, (numero, titulo, texto) in enumerate(tarjetas):
            a = base.progreso(t, 0.45 + i * 0.2, 0.55)
            if a <= 0.01:
                continue
            p.save()
            p.setOpacity(a)
            x = 73 + i * (ancho + gap)
            y = y0 + (1 - a) * 22
            p.setPen(QPen(QColor(255, 255, 255, 34), 1.3))
            p.setBrush(QColor(255, 255, 255, 15))
            p.drawRoundedRect(QRectF(x, y, ancho, h), 24, 24)
            color = paleta[i % len(paleta)]
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(color))
            p.drawRoundedRect(QRectF(x + 22, y + 22, 46, 30), 10, 10)
            base.texto(p, x + 22, y + 22, 46, 30, numero, 15, base.BOLD, "#0B1020",
                       Qt.AlignmentFlag.AlignCenter)
            base.texto(p, x + 22, y + 68, ancho - 44, 66, titulo, 26, base.BOLD, "#FFFFFF",
                       Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop, wrap=True)
            base.texto(p, x + 22, y + 140, ancho - 44, h - 158, texto, 19, base.MEDIUM, "#C5D1E7",
                       Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop, wrap=True)
            p.restore()

    return escena


def escena_cierre() -> callable:
    def escena(p: QPainter, t: float) -> None:
        base.fondo(p, t, "#2E5BEA", "#7B46F0")
        a_logo = base.progreso(t, 0.0, 0.6)
        if a_logo > 0.01:
            p.save()
            p.setOpacity(a_logo)
            p.drawImage(QRectF(W / 2 - 52, 66 + (1 - a_logo) * 14, 104, 104), base.logo_render(208))
            p.restore()
        a1 = base.progreso(t, 0.12, 0.55)
        if a1 > 0.01:
            p.save()
            p.setOpacity(a1)
            base.texto(p, 40, 190, W - 80, 60, "Gracias por verlo.", 56, base.BLACK, "#FFFFFF",
                       Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
            base.texto_degradado(p, 40, 252, W - 80, 56, "Hecho en español.", 46, base.BOLD,
                                 "#8FB2FF", "#D8B8FF", Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
            base.texto(p, 80, 326, W - 160, 64, "Simple, privado y sin cuentas. Gratis para PC e iPhone.", 24,
                       base.MEDIUM, "#C5D1E7", Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop, wrap=True)
            p.restore()
        a_url = base.progreso(t, 0.35, 0.55)
        if a_url > 0.01:
            p.save()
            p.setOpacity(a_url)
            rect = QRectF(W / 2 - 320, 408 + (1 - a_url) * 14, 640, 70)
            p.setPen(QPen(QColor(255, 255, 255, 46), 1.4))
            p.setBrush(QColor(255, 255, 255, 22))
            p.drawRoundedRect(rect, 18, 18)
            base.texto(p, rect.left(), rect.top(), rect.width(), rect.height(), WEB, 32, base.BOLD, "#FFFFFF",
                       Qt.AlignmentFlag.AlignCenter)
            base.texto(p, 80, 492, W - 160, 34, "YouTube: @NavegadorMovil  ·  Comentarios: am4437612@gmail.com", 21,
                       base.MEDIUM, "#C5D1E7", Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop, wrap=True)
            p.restore()
        # Píldoras centradas (se calculan con QFontMetrics).
        a_p = base.progreso(t, 0.55, 0.55)
        if a_p > 0.01:
            from PySide6.QtGui import QFontMetrics

            p.save()
            p.setOpacity(a_p)
            etiquetas = [("PC 1.2.0", "#7C9DFF"), ("iPhone 1.2.0", "#C4A7FF"), ("Web sin terceros", "#3DDC97"),
                         ("Gratis", "#FFC14D")]
            f = base.fuente(18, base.DEMIBOLD)
            fm = QFontMetrics(f)
            sep = 10
            total = sum(fm.horizontalAdvance(t) + 49 for t, _ in etiquetas) + sep * (len(etiquetas) - 1)
            x = W / 2 - total / 2
            for texto, color in etiquetas:
                ancho = fm.horizontalAdvance(texto) + 49
                p.setPen(QPen(QColor(255, 255, 255, 36), 1.1))
                p.setBrush(QColor(255, 255, 255, 17))
                p.drawRoundedRect(QRectF(x, 566, ancho, 38), 19, 19)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(color))
                p.drawEllipse(QPointF(x + 19, 585), 4.6, 4.6)
                p.setPen(QColor("#F3F6FF"))
                p.setFont(f)
                p.drawText(QRectF(x + 30, 566, ancho - 36, 38), int(Qt.AlignmentFlag.AlignVCenter), texto)
                x += ancho + sep
            p.restore()

    return escena


# --------------------------------------------------------------------------- #
# Guion y escenas
# --------------------------------------------------------------------------- #

GUION: list[dict] = [
    {
        "clave": "intro",
        "min": 5.6,
        "texto": (
            "Navegador Móvil es un navegador gratuito, hecho en español y pensado para quien quiere algo "
            "simple y privado. En este vídeo te cuento el enfoque del proyecto, cómo funciona y cómo puedes probarlo."
        ),
        "escena": mas.escena_portada(
            "CÓMO FUNCIONA Y POR QUÉ", "Simple, privado", "y en español.",
            "Navegador Móvil: el enfoque del proyecto, explicado de principio a fin.",
            [("PC 1.2.0", "#7C9DFF"), ("iPhone 1.2.0", "#C4A7FF"), ("Web oficial", "#3DDC97")],
            pie="VÍDEO EXPLICATIVO · NAVEGADOR MÓVIL"),
    },
    {
        "clave": "problema",
        "min": 5.2,
        "texto": (
            "Navegar hoy suele ser más complicado de lo necesario: registro, avisos de cookies, rastreadores "
            "y menús interminables. Y la privacidad queda muchas veces como una opción escondida."
        ),
        "escena": escena_explica(
            "EL PUNTO DE PARTIDA", "Navegar es", "más pesado.",
            "Cada vez más pasos para algo que debería ser sencillo.",
            ["Registro, avisos de cookies y menús interminables.",
             "Rastreadores y anuncios que te siguen por la web.",
             "Privacidad escondida y poco espacio para el español."],
            "#3B1E86", "#5B37D6", "#E3D4FF", ("#C6ACFF", "#F0C8FF"), "#8B5CF6"),
    },
    {
        "clave": "enfoque",
        "min": 5.2,
        "texto": (
            "Nuestro enfoque son cuatro decisiones: simple, con una interfaz clara; privado por defecto, con el "
            "bloqueo, HTTPS y las señales de privacidad ya activados; en español, de principio a fin; y sin cuentas ni telemetría."
        ),
        "escena": escena_tarjetas(
            "EL ENFOQUE", "Cuatro decisiones", "muy sencillas.",
            "Lo que define a Navegador Móvil antes que cualquier función.",
            [("01", "Simple", "Interfaz clara y directa, sin menús infinitos."),
             ("02", "Privado por defecto", "Bloqueo, HTTPS y DNT/GPC ya activados de inicio."),
             ("03", "En español", "Interfaz, textos y documentación de principio a fin."),
             ("04", "Sin cuentas", "Sin registro, sin anuncios y sin telemetría.")],
            "#2E5BEA", "#6B46E5",
        ),
    },
    {
        "clave": "arquitectura",
        "min": 5.2,
        "texto": (
            "¿Cómo está hecho? En Windows, con Python y PySide6, que usa el motor Chromium de Qt WebEngine. "
            "En iPhone, con Swift, UIKit y WKWebView. Y la web oficial es HTML, CSS y JavaScript, sin recursos de terceros."
        ),
        "escena": escena_tarjetas(
            "CÓMO ESTÁ HECHO", "Tres piezas,", "una misma idea.",
            "Tecnología sencilla y probada para cada plataforma.",
            [("PC", "Python + PySide6", "Motor Chromium (Qt WebEngine), ventana con aspecto móvil, 37 apps y bloqueo de red."),
             ("iOS", "Swift + UIKit", "WKWebView y reglas de contenido WebKit. Misma lista de rastreadores y apps."),
             ("Web", "HTML, CSS y JS", "Estática y sin recursos de terceros. Buscador, apps y comprobador en tu navegador.")],
            "#6B46E5", "#2FA7D8", "#C5B2FF", ("#7FA3FF", "#D1A2FF"),
            ("#FF6B9E", "#7C9DFF", "#3DDC97"),
        ),
    },
    {
        "clave": "incluye",
        "min": 5.2,
        "texto": (
            "Todo en un solo sitio: buscador con seis motores, treinta y siete apps en nueve categorías, "
            "bloqueo de cuarenta y cuatro dominios de rastreo, modo privado y un apartado de comentarios para escribirme al privado."
        ),
        "escena": mas.escena_paso_telefono(
            "QUÉ INCLUYE", "Todo en", "un solo sitio.",
            "Buscador, apps, seguridad y comentarios, sin instalar nada para empezar en la web.",
            [("Buscador con 6 motores", ""), ("37 apps en 9 categorías", ""),
             ("44 rastreadores bloqueados", ""), ("Modo privado y comentarios", "")],
            "#2E5BEA", "#6B46E5", "#8FB1FF", ("#8FB2FF", "#D8B8FF"), "#4F7DFF"),
    },
    {
        "clave": "probar",
        "min": 5.6,
        "texto": (
            "Pruébalo gratis en navegador-movil punto beacon punto host. Ahí puedes usar el buscador, el lanzador "
            "de apps y el comprobador de rastreadores, y descargar la versión para PC o el proyecto para iPhone. "
            "Escanea el código QR y abre la web."
        ),
        "escena": mas.escena_cta_web(
            "Pruébalo gratis.", "en PC y en iPhone.", grado=("#8FB2FF", "#D8B8FF")),
    },
    {
        "clave": "limites",
        "min": 6.4,
        "texto": (
            "Y con honestidad: la lista de bloqueo es una selección de cuarenta y cuatro dominios, no una lista "
            "EasyList completa. En iPhone, el motor es WebKit y el archivo para instalar hay que compilarlo y "
            "firmarlo en un Mac con Xcode. Además, el ejecutable de Windows no está firmado, así que SmartScreen puede pedir confirmación."
        ),
        "escena": escena_explica(
            "LÍMITES Y TRANSPARENCIA", "Con", "honestidad.",
            "Estas son las limitaciones reales del proyecto, sin letra pequeña.",
            ["No es EasyList: 44 dominios a mano; no oculta huecos de anuncios.",
             "En iPhone el motor es WebKit: algunas webs o vídeos pueden variar.",
             "Falta firmar: el .ipa se compila en un Mac con Xcode y SmartScreen puede avisar."],
            "#1C9B7A", "#3566F0", "#6FE3BE", ("#5DE0C2", "#7EA8FF"), "#2BC7A0"),
    },
    {
        "clave": "cierre",
        "min": 5.6,
        "texto": (
            "Eso es Navegador Móvil: simple, privado y en español. Si tienes dudas o ideas, escríbeme. "
            "Nos vemos en YouTube, como arroba Navegador Móvil."
        ),
        "escena": escena_cierre(),
    },
]


# --------------------------------------------------------------------------- #
# Audio: narración (edge-tts) + música (síntesis propia)
# --------------------------------------------------------------------------- #

def _ffmpeg_exe() -> str:
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


async def _tts(texto: str, mp3: Path) -> None:
    import edge_tts
    communicator = edge_tts.Communicate(texto, VOZ, rate=RITMO)
    await communicator.save(str(mp3))


def _duracion_wav(ruta: Path) -> float:
    with wave.open(str(ruta), "rb") as w:
        return w.getnframes() / float(w.getframerate())


def preparar_narracion(tmp: Path) -> tuple[list[float], Path]:
    """Genera la voz de cada escena y la mezcla en una pista de narración continua."""
    ffmpeg = _ffmpeg_exe()
    duraciones: list[float] = []
    pistas: list[tuple[Path, float]] = []
    for i, item in enumerate(GUION):
        mp3 = tmp / f"voz_{i}.mp3"
        wav = tmp / f"voz_{i}.wav"
        asyncio.run(_tts(item["texto"], mp3))
        subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-i", str(mp3), "-ar", "48000", "-ac", "2",
                        "-c:a", "pcm_s16le", str(wav)], check=True)
        dur_voz = _duracion_wav(wav)
        dur = max(item["min"], 1.0 + dur_voz + 1.2)
        duraciones.append(round(dur, 2))
        pistas.append((wav, 0.85))

    total = sum(duraciones)
    buffer = bytearray(int(round(total * 48000)) * 4)
    inicio = 0.0
    for dur, (wav, retardo) in zip(duraciones, pistas):
        with wave.open(str(wav), "rb") as w:
            datos = w.readframes(w.getnframes())
        pos = int(round((inicio + retardo) * 48000)) * 4
        buffer[pos:pos + len(datos)] = datos
        inicio += dur

    narracion = tmp / "narracion.wav"
    with wave.open(str(narracion), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(48000)
        w.writeframes(bytes(buffer))
    return duraciones, narracion


# --------------------------------------------------------------------------- #
# Render
# --------------------------------------------------------------------------- #

def render_video(salida: Path, escenas: list[tuple[float, callable]], narracion: Path, total: float) -> None:
    import imageio_ffmpeg

    inicios: list[float] = []
    acumulado = 0.0
    for dur, _ in escenas:
        inicios.append(acumulado)
        acumulado += dur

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

    fade = 0.6

    def cuadro_en(t: float) -> QImage:
        indice = len(escenas) - 1
        for i in range(len(escenas)):
            if inicios[i] <= t < inicios[i] + escenas[i][0]:
                indice = i
                break
        t_local = t - inicios[indice]
        actual = render_escena(indice, t_local)
        if indice > 0 and t_local < fade:
            anterior = render_escena(indice - 1, escenas[indice - 1][0])
            mezcla = base.ease_in_out(t_local / fade)
            final = QImage(anterior)
            p = QPainter(final)
            p.setOpacity(mezcla)
            p.drawImage(0, 0, actual)
            p.end()
            actual = final
        if t < 0.6:
            p = QPainter(actual)
            p.fillRect(0, 0, W, HH, QColor(0, 0, 0, int(255 * (1 - base.ease_in_out(t / 0.6)))))
            p.end()
        if t > total - 0.8:
            p = QPainter(actual)
            p.fillRect(0, 0, W, HH, QColor(0, 0, 0, int(255 * base.ease_in_out((t - (total - 0.8)) / 0.8))))
            p.end()
        return actual

    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    with tempfile.TemporaryDirectory() as tmpdir:
        musica = Path(tmpdir) / "musica.wav"
        sh.generar_audio(musica, total, 0.94)
        cmd = [
            ffmpeg, "-y", "-loglevel", "error",
            "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{HH}", "-r", str(FPS), "-i", "-",
            "-i", str(narracion), "-i", str(musica),
            "-filter_complex",
            "[1:a]volume=0.95[v];[2:a]volume=0.11[m];[v][m]amix=inputs=2:duration=longest:normalize=0,"
            "loudnorm=I=-16:TP=-1.5:LRA=11[a]",
            "-map", "0:v", "-map", "[a]",
            "-c:v", "libx264", "-preset", "slow", "-crf", "28", "-tune", "animation", "-pix_fmt", "yuv420p",
            "-profile:v", "high", "-level", "4.0", "-movflags", "+faststart",
            "-c:a", "aac", "-b:a", "96k", "-ar", "48000", "-shortest", str(salida),
        ]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        for i in range(int(round(total * FPS))):
            cuadro = cuadro_en(i / FPS).convertToFormat(QImage.Format.Format_RGBA8888)
            proc.stdin.write(bytes(cuadro.constBits()))
        proc.stdin.close()
        if proc.wait() != 0:
            raise RuntimeError("ffmpeg falló al generar el vídeo explicativo")


def main() -> int:
    if "--preview" in sys.argv:
        for i, item in enumerate(GUION, 1):
            img = QImage(W, HH, QImage.Format.Format_ARGB32_Premultiplied)
            img.fill(QColor("#070B14"))
            p = QPainter(img)
            p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
            p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
            item["escena"](p, 2.6)
            p.end()
            ruta = SALIDA_H / f"vista_explicativo_{i}_{item['clave']}.png"
            img.save(str(ruta), "PNG")
            print("Vista previa:", ruta.name)
        return 0

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        duraciones, narracion = preparar_narracion(tmp)
        total = sum(duraciones)
        print("Duraciones por escena:")
        acumulado = 0.0
        for item, dur in zip(GUION, duraciones):
            m, s = divmod(int(acumulado), 60)
            print(f"  {m:02d}:{s:02d}  {item['clave']:<13} {dur:5.2f} s")
            acumulado += dur
        print(f"Total: {total:.1f} s")
        escenas = [(dur, item["escena"]) for item, dur in zip(GUION, duraciones)]
        salida = SALIDA_H / "explicativo-enfoque-navegador-movil.mp4"
        render_video(salida, escenas, narracion, total)
        print(f"Vídeo explicativo: {total:.1f} s, {salida.stat().st_size / 1048576:.2f} MB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
