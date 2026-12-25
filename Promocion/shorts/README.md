# YouTube Shorts de Navegador Móvil

Siete vídeos verticales 9:16 (720×1280, 30 fps, H.264 + AAC, 48 kHz) generados para el canal **Navegador Móvil**. Los seis primeros están subidos y en **Público** (verificados en <https://www.youtube.com/@NavegadorMovil/shorts> el 25/12/2026). El Short 7 está generado y listo para subir: YouTube mostró «Daily upload limit reached» y pide esperar 24 h o verificar el canal con un teléfono.

| Archivo | Título en YouTube | Enlace | Duración | Estado |
| --- | --- | --- | --- | --- |
| `short-1-navegador-movil.mp4` | Navegador Móvil: tu navegador simple y privado en 18 segundos | <https://youtube.com/shorts/puJpqpeEZ00> | 0:19 | Público |
| `short-2-modo-privado.mp4` | Modo privado en Navegador Móvil: navega sin dejar rastro | <https://youtube.com/shorts/yYGcySBXo-Y> | 0:16 | Público |
| `short-3-37-apps.mp4` | 37 apps en un solo navegador: Navegador Móvil | <https://youtube.com/shorts/C_LFOXyJ9Ic> | 0:15 | Público |
| `short-4-web-oficial.mp4` | La web oficial de Navegador Móvil: buscador, 37 apps y seguridad | <https://youtube.com/shorts/xUMT15XV7tA> | 0:19 | Público |
| `short-5-como-descargar.mp4` | Cómo descargar Navegador Móvil gratis en PC e iPhone | <https://youtube.com/shorts/sXehieZZycQ> | 0:19 | Público |
| `short-6-comentarios.mp4` | Comentarios y sugerencias en Navegador Móvil: escríbeme al privado | <https://youtube.com/shorts/INo4VbptaB4> | 0:15 | Público |
| `short-7-3-razones.mp4` | 3 razones para usar Navegador Móvil: gratis, privado y con 37 apps | — | 0:19 | Listo para subir (límite diario de YouTube) |

Incluyen música ambiental sintetizada, escenas animadas con capturas reales de la app y de la web oficial, y un cierre con la web oficial y código QR. Los pósteres `vista_short*.png` son fotogramas de control.

Descripciones publicadas (y de reserva para el Short 7):

- **Short 1:** «Conoce Navegador Móvil en 18 segundos: buscador con 6 motores, 37 apps, modo privado y bloqueo de rastreadores. Gratis para PC e iPhone.» + web + `#NavegadorMovil #Navegador #Privacidad #PC #iPhone #Shorts`.
- **Short 2:** «Así funciona el modo privado de Navegador Móvil: sin historial, sin cookies al cerrar y con bloqueo de rastreadores. Gratis para PC e iPhone.» + web + `#ModoPrivado #Privacidad #NavegadorMovil #Navegador #Shorts`.
- **Short 3:** «Google, WhatsApp, YouTube, Instagram, Mercado Libre y muchas más: 37 apps en 9 categorías dentro de Navegador Móvil. Fija tus favoritas en Mis apps.» + web + `#Apps #NavegadorMovil #Navegador #Productividad #Shorts`.
- **Short 4:** «Descubre navegador-movil.beacon.host: busca en la web, abre tus 37 apps favoritas, comprueba dominios rastreadores y descarga Navegador Móvil gratis.» + web + `#NavegadorMovil #Navegador #Web #Privacidad #Shorts`.
- **Short 5:** «Descarga Navegador Móvil en 3 pasos: entra en navegador-movil.beacon.host, elige tu versión para Windows o el proyecto Xcode para iPhone y empieza a navegar con privacidad.» + web + `#NavegadorMovil #Navegador #Descargar #PC #iPhone #Shorts`.
- **Short 6:** «Nuevo en Navegador Móvil 1.2.0: escribe tu comentario, sugerencia o error y envíalo por correo a am4437612@gmail.com con un clic. También puedes guardarlo en tu dispositivo.» + web + `#NavegadorMovil #Navegador #Comentarios #PC #iPhone #Shorts`.
- **Short 7 (para cuando se pueda subir):** «Tres razones para probar Navegador Móvil: modo privado sin historial, bloqueo de 44 rastreadores y 37 apps en un solo navegador. Gratis para PC e iPhone.» + web + `#NavegadorMovil #Navegador #Privacidad #37Apps #PC #iPhone #Shorts`.

Los Shorts 1–3 se generan con `../herramientas/generar_shorts.py`; los Shorts 4 y 5, con `../herramientas/generar_mas_videos.py`; el vídeo de novedades 1.2.0 y los Shorts 6 y 7, con `../herramientas/generar_videos_comentarios.py`. Todos necesitan `imageio-ffmpeg` y `qrcode` instalados en el entorno de Python.
