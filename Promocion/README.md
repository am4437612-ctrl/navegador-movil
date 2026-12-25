# Promoción de Navegador Móvil

Esta carpeta reúne las **fuentes** de la promoción del proyecto. Los vídeos, pósteres y miniaturas no se versionan aquí: se generan con los scripts y se publican en el canal de YouTube [@NavegadorMovil](https://www.youtube.com/@NavegadorMovil).

| Archivo | Qué hace |
| --- | --- |
| `herramientas/generar_anuncio.py` | Anuncio principal 16:9 (24 s) y miniatura. |
| `herramientas/generar_shorts.py` | Shorts 1–3 (verticales 9:16): presentación, modo privado y 37 apps. |
| `herramientas/generar_mas_videos.py` | Recorrido por la web oficial, tutorial de descarga y Shorts 4–5. |
| `herramientas/generar_videos_comentarios.py` | Novedades 1.2.0 (Comentarios y sugerencias) y Shorts 6–7. |
| `herramientas/generar_explicativo.py` | Vídeo explicativo de 2:10 sobre el enfoque, cómo funciona y cómo probarlo, con narración sintetizada en español (edge-tts) y música propia. |
| `herramientas/generar_marca.py` | Avatar, banner y marca de agua del canal. |
| `marca/` | Recursos de identidad ya aplicados al canal y la descripción base. |
| `ficha-youtube.md` | Fichas, títulos, descripciones y estado de publicación de los vídeos. |
| `shorts/README.md` | Fichas y descripciones de los Shorts. |

## Requisitos para regenerar

```powershell
cd NavegadorMovil
.\.venv\Scripts\python.exe -m pip install PySide6 imageio-ffmpeg qrcode edge-tts
```

Los scripts usan capturas reales de la app (`NavegadorMovil/docs/`) y de la web (`SitioWeb/docs/`), el logotipo (`SitioWeb/assets/logo.svg`) y la hoja de estilos de la app. La música y la voz son sintetizadas (no hay pistas ni locuciones de terceros).

## Ejemplos

```powershell
# Desde la raíz del repositorio
NavegadorMovil\.venv\Scripts\python.exe Promocion\herramientas\generar_explicativo.py
NavegadorMovil\.venv\Scripts\python.exe Promocion\herramientas\generar_explicativo.py --preview
NavegadorMovil\.venv\Scripts\python.exe Promocion\herramientas\generar_videos_comentarios.py
```

El vídeo explicativo necesita conexión a Internet para generar la narración con `edge-tts` (`es-ES-AlvaroNeural`). El resto de scripts funciona sin conexión una vez instaladas las dependencias.
