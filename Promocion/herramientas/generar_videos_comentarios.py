#!/usr/bin/env python3
"""Genera más vídeos para YouTube: novedades 1.2.0 (Comentarios y sugerencias),
Short 6 (Comentarios y sugerencias) y Short 7 (3 razones para usar la app).

Requiere PySide6, imageio-ffmpeg y qrcode (ver README de Promocion).
Uso:
    NavegadorMovil\\.venv\\Scripts\\python.exe Promocion\\herramientas\\generar_videos_comentarios.py
    ... --preview
"""
from __future__ import annotations

import math
import os
import sys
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
from PySide6.QtCore import QRectF, Qt  # noqa: E402
from PySide6.QtGui import QColor, QImage, QPainter  # noqa: E402

CAPTURAS = RAIZ / "NavegadorMovil" / "docs"
SALIDA_H = RAIZ / "Promocion"
SALIDA_S = RAIZ / "Promocion" / "shorts"

WEB = "navegador-movil.beacon.host"
W, HH = base.W, base.H


def escena_paso_telefono_ruta(ruta: Path, etiqueta: str, linea1: str, linea2: str, subtitulo: str,
                              bullets: list[tuple[str, str]], acento_a: str, acento_b: str,
                              color_etiq: str, grado: tuple[str, str], halo_c: str) -> callable:
    """Escena horizontal con un móvil real (captura 9:19,5) a la derecha y texto a la izquierda."""
    def escena(p: QPainter, t: float) -> None:
        base.fondo(p, t, acento_a, acento_b)
        pr_phone = base.progreso(t, 0.05, 0.7)
        flotar = math.sin(t * 1.1) * 6.0
        base.halo_telefono(p, 955, 365, halo_c, 350, pr_phone)
        base.dibujar_telefono(p, str(ruta), 955 + (1 - pr_phone) * 50, 63, 590,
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


NOVEDADES = [
    (3.0, mas.escena_portada(
        "NOVEDADES 1.2.0", "Cuéntame", "lo que piensas.",
        "Nuevo apartado de Comentarios y sugerencias en Navegador Móvil.",
        [("Comentarios", "#7C9DFF"), ("Contacto privado", "#FF6B9E"),
         ("PC 1.2.0", "#3DDC97"), ("iPhone 1.2.0", "#FFC14D")],
        pie="NOVEDADES · PC 1.2.0 · iPHONE 1.2.0")),
    (5.4, escena_paso_telefono_ruta(
        CAPTURAS / "captura_comentarios.png", "CONTACTO PRIVADO", "Escríbeme", "al privado.",
        "Sugerencias, errores o felicitaciones directos a mi correo; solo yo lo leo.",
        [("Correo: am4437612@gmail.com", ""), ("Botones para escribir o copiar el correo", ""),
         ("También en YouTube: @NavegadorMovil", "")],
        "#2E5BEA", "#6B46E5", "#8FB1FF", ("#8FB2FF", "#D8B8FF"), "#4F7DFF")),
    (5.4, escena_paso_telefono_ruta(
        CAPTURAS / "captura_comentarios_lista.png", "TUS COMENTARIOS", "Guarda, envía", "y repite.",
        "Se quedan solo en tu dispositivo hasta que tú los envíes.",
        [("5 tipos y hasta 2000 caracteres", ""), ("«Enviar por correo» abre tu app de correo", ""),
         ("Reenviar, copiar o eliminar con un toque", "")],
        "#1C9B7A", "#3566F0", "#6FE3BE", ("#5DE0C2", "#7EA8FF"), "#2BC7A0")),
    (4.4, mas.escena_cta_web("Escríbeme", "al privado.", grado=("#8FB2FF", "#D8B8FF"))),
]

SHORT_COMENTARIOS = {
    "archivo": "short-6-comentarios.mp4",
    "titulo": "Comentarios y sugerencias en Navegador Móvil: escríbeme al privado",
    "descripcion": "Nuevo en Navegador Móvil 1.2.0: escribe tu comentario, sugerencia o error y "
                   "envíalo por correo a am4437612@gmail.com con un clic. También puedes guardarlo "
                   "en tu dispositivo.\n\nhttps://navegador-movil.beacon.host\n\n"
                   "#NavegadorMovil #Navegador #Comentarios #PC #iPhone #Shorts",
    "tono": 0.96,
    "escenas": [
        (2.4, sh.escena_gancho("NUEVO EN 1.2.0", "Cuéntame", "lo que piensas.",
                               "Comentarios y sugerencias en Navegador Móvil.", "#2E5BEA", "#7B46F0",
                               grado=("#93B2FF", "#D8B8FF"))),
        (4.2, sh.escena_telefono(str(CAPTURAS / "captura_comentarios.png"), "CONTACTO PRIVADO", "Escríbeme",
                                 "al privado.", "Sugerencias, errores o felicitaciones: solo yo los leo.",
                                 [("Correo privado", "#7C9DFF"), ("PC e iPhone", "#C4A7FF"), ("Gratis", "#3DDC97")],
                                 "#2E5BEA", "#6B46E5", grado=("#8FB2FF", "#D8B8FF"), acento_halo="#4F7DFF")),
        (4.2, sh.escena_telefono(str(CAPTURAS / "captura_comentarios_lista.png"), "TUS COMENTARIOS",
                                 "Guarda, envía", "y borra.",
                                 "Se quedan en tu dispositivo hasta que tú los envíes.",
                                 [("Hasta 2000", "#FFC14D"), ("5 tipos", "#FF6B9E"),
                                  ("Enviar por correo", "#3DDC97")],
                                 "#6B46E5", "#2FA7D8", color_etiqueta="#C5B2FF",
                                 grado=("#7FA3FF", "#D1A2FF"), acento_halo="#7B61FF")),
        (3.9, sh.escena_cta("#2E5BEA", "#7B46F0")),
    ],
}

SHORT_RAZONES = {
    "archivo": "short-7-3-razones.mp4",
    "titulo": "3 razones para usar Navegador Móvil: gratis, privado y con 37 apps",
    "descripcion": "Tres razones para probar Navegador Móvil: modo privado sin historial, bloqueo de "
                   "44 rastreadores y 37 apps en un solo navegador. Gratis para PC e iPhone.\n\n"
                   "https://navegador-movil.beacon.host\n\n"
                   "#NavegadorMovil #Navegador #Privacidad #37Apps #PC #iPhone #Shorts",
    "tono": 1.02,
    "escenas": [
        (2.4, sh.escena_gancho("3 RAZONES", "¿Un navegador", "más simple?",
                               "Navegador Móvil, gratis y en español.", "#2E5BEA", "#6B46E5",
                               grado=("#8FB2FF", "#D8B8FF"))),
        (4.1, sh.escena_telefono(str(CAPTURAS / "captura_privada.png"), "RAZÓN 1 · MODO PRIVADO",
                                 "Navega sin", "dejar rastro.",
                                 "Sin historial y con las cookies borradas al cerrar la pestaña.",
                                 [("Sin historial", "#C4A7FF"), ("Sin cookies", "#7C9DFF"),
                                  ("Al cerrar", "#3DDC97")],
                                 "#3B1E86", "#5B37D6", color_etiqueta="#E3D4FF",
                                 grado=("#C6ACFF", "#F0C8FF"), acento_halo="#8B5CF6")),
        (4.1, sh.escena_telefono(str(CAPTURAS / "captura_seguridad.png"), "RAZÓN 2 · SEGURIDAD",
                                 "44 rastreadores", "bloqueados.",
                                 "HTTPS obligatorio, Do Not Track y lista de bloqueo propia.",
                                 [("44 bloqueados", "#3DDC97"), ("HTTPS", "#7C9DFF"),
                                  ("DNT/GPC", "#C4A7FF")],
                                 "#1C9B7A", "#3566F0", color_etiqueta="#6FE3BE",
                                 grado=("#5DE0C2", "#7EA8FF"), acento_halo="#2BC7A0")),
        (4.1, sh.escena_telefono(str(CAPTURAS / "captura_apps.png"), "RAZÓN 3 · 37 APPS",
                                 "Todo a mano", "en un toque.",
                                 "Buscadores, redes, compras y más, con tus favoritas en Mis apps.",
                                 [("37 apps", "#FF6B9E"), ("9 categorías", "#FFC14D"),
                                  ("Mis apps", "#7C9DFF")],
                                 "#6B46E5", "#2FA7D8", color_etiqueta="#C5B2FF",
                                 grado=("#7FA3FF", "#D1A2FF"), acento_halo="#7B61FF")),
        (3.9, sh.escena_cta("#2E5BEA", "#7B46F0")),
    ],
}


def main() -> int:
    if "--preview" in sys.argv:
        for i, (dur, fn) in enumerate(NOVEDADES):
            img = QImage(W, HH, QImage.Format.Format_ARGB32_Premultiplied)
            img.fill(QColor("#070B14"))
            p = QPainter(img)
            p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
            p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
            fn(p, min(dur - 0.6, 2.2))
            p.end()
            ruta = SALIDA_H / f"vista_novedades_{i + 1}.png"
            img.save(str(ruta), "PNG")
            print("Vista previa:", ruta.name)
        for short in (SHORT_COMENTARIOS, SHORT_RAZONES):
            for i, (dur, fn) in enumerate(short["escenas"]):
                img = QImage(sh.W, sh.H, QImage.Format.Format_ARGB32_Premultiplied)
                img.fill(QColor("#070B14"))
                p = QPainter(img)
                p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
                p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
                p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
                fn(p, min(dur - 0.6, 1.9))
                p.end()
                ruta = SALIDA_S / f"vista_{short['archivo'][:-4]}_{i + 1}.png"
                img.save(str(ruta), "PNG")
                print("Vista previa:", ruta.name)
        return 0

    mas.render_horizontal("novedades-comentarios-1.2.0", NOVEDADES, 1.0, SALIDA_H / "novedades-comentarios-1.2.0.mp4")
    sh.renderizar_short(SHORT_COMENTARIOS, SALIDA_S / SHORT_COMENTARIOS["archivo"])
    sh.renderizar_short(SHORT_RAZONES, SALIDA_S / SHORT_RAZONES["archivo"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
