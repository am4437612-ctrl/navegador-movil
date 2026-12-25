# Navegador Móvil

[![Verificación estática y pruebas](https://github.com/am4437612-ctrl/navegador-movil/actions/workflows/verificar.yml/badge.svg)](https://github.com/am4437612-ctrl/navegador-movil/actions/workflows/verificar.yml)
[![Compilar iPhone (Xcode)](https://github.com/am4437612-ctrl/navegador-movil/actions/workflows/ios-build.yml/badge.svg)](https://github.com/am4437612-ctrl/navegador-movil/actions/workflows/ios-build.yml)
[![Licencia MIT](https://img.shields.io/badge/licencia-MIT-blue.svg)](LICENSE)

**Un navegador gratuito con mentalidad móvil para PC e iPhone: simple, privado y en español.**

- 🌐 **Web oficial:** <https://navegador-movil.beacon.host> (incluye contador de descargas, notificador de nuevas versiones y lista de versiones)
- 🎬 **Lista de reproducción «Guías y novedades»:** <https://www.youtube.com/playlist?list=PLayUK0hueDnk>
- 🐙 **Repositorio:** <https://github.com/am4437612-ctrl/navegador-movil>
- ⬇️ **Descargas (Release v1.2.0):** <https://github.com/am4437612-ctrl/navegador-movil/releases/tag/v1.2.0>
- ▶️ **YouTube:** <https://www.youtube.com/@NavegadorMovil>
- ✉️ **Contacto privado:** am4437612@gmail.com
- 💬 **Comentarios y sugerencias:** dentro de la app (PC e iPhone), en el menú ⋮ o en la portada.

> **Estado:** PC **1.2.0** · iPhone **1.2.0** · Web publicada. La app de PC está probada en Windows; el proyecto de iPhone pasa la verificación estática y **compila para el simulador en GitHub Actions con Xcode** (`ios-build.yml`, sin firma). Falta firmarlo con una cuenta de Apple y probarlo en un iPhone real desde un Mac.

## Qué es

Navegador Móvil es un navegador real, no una maqueta: carga páginas con Chromium (Qt WebEngine) en PC y con WKWebView en iPhone, guarda historial, marcadores, descargas y ajustes, y añade lo que falta en un navegador cotidiano:

- **Simple:** interfaz pensada para una ventana estrecha, con barra de direcciones clara, botones grandes y textos en español.
- **Privado por defecto:** bloqueo de 44 dominios de anuncios, analítica y rastreo, HTTPS obligatorio, cabeceras Do Not Track y Global Privacy Control, modo privado sin historial y borrado de cookies y caché al salir (opcional).
- **En español:** interfaz, documentación, web y canales de ayuda.
- **Sin cuentas, sin anuncios y sin telemetría:** no hay registro, no hay servidores propios y no se envía nada a terceros.
- **Comentarios y sugerencias:** escribes tu comentario y «Enviar por correo» abre tu programa de correo con el mensaje listo para enviarlo al correo privado. Los comentarios se guardan solo en tu dispositivo hasta que tú los envías.

## Contenido del repositorio

| Carpeta | Contenido |
| --- | --- |
| [`NavegadorMovil/`](NavegadorMovil/) | App de PC (Python + PySide6/Qt WebEngine), código fuente, iconos, instalador, pruebas y capturas. |
| [`NavegadoriPhone/`](NavegadoriPhone/) | Proyecto Xcode 1.2.0 en Swift/UIKit/WKWebView, assets y verificador estático. |
| [`SitioWeb/`](SitioWeb/) | Web oficial estática (HTML, CSS y JS sin recursos de terceros): buscador, 37 apps, comprobador de rastreadores, contador de descargas, notificador de nuevas versiones, lista de versiones, descargas, PWA y verificación. |
| [`Promocion/`](Promocion/) | Herramientas que generan los vídeos y la marca del canal de YouTube, fichas y textos de publicación (los vídeos no se versionan; se generan con los scripts). |
| [`.github/workflows/`](.github/workflows/) | Integración continua: verificación estática, pruebas de PC, compilación del proyecto de iPhone en Xcode y revisión periódica semanal (lunes 09:00 UTC) con aviso si hay una versión nueva en GitHub. |

## Descargas

- **Web oficial y descargas:** <https://navegador-movil.beacon.host>
- **Paquete de PC 1.2.0 (Windows 10/11, 64 bits):** [NavegadorMovil-PC-1.2.0.zip](https://github.com/am4437612-ctrl/navegador-movil/releases/download/v1.2.0/NavegadorMovil-PC-1.2.0.zip) — 158.081.311 bytes, SHA-256 `4ddb21a84ecc8344112362d814a337587d8e7b9b8f5ce1c85e38409526ce4a5e`. Incluye instalador sin administrador, versión portable y `LEEME.txt`, además del panel Comentarios y sugerencias.
- **Proyecto de iPhone 1.2.0:** [NavegadorMovil-iPhone-1.2.0-fuente.zip](https://github.com/am4437612-ctrl/navegador-movil/releases/download/v1.2.0/NavegadorMovil-iPhone-1.2.0-fuente.zip) (239.636 bytes, SHA-256 `4afd8c97849d9b409b6500616aa4d4f9f09ef43eb87b78c57e77b674f65a63fc`) y en [`SitioWeb/descargas/`](SitioWeb/descargas/). No incluye `.ipa` firmado: se compila y firma en Xcode con tu cuenta de Apple.

## Probar la app de PC desde el código

Requisitos: Windows, Linux o macOS con Python 3.10 o superior (probado con Python 3.12) y PySide6 6.8 o superior.

```powershell
cd NavegadorMovil
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

En Windows también puedes hacer doble clic en `NavegadorMovil\run.bat`. Para empaquetar el `.exe` y el ZIP con el instalador:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
.\.venv\Scripts\python.exe build_pc.py
```

Más detalle (atajos, seguridad, datos que guarda, instalación y solución de problemas) en [`NavegadorMovil/README.md`](NavegadorMovil/README.md).

## Abrir el proyecto de iPhone

Requisitos: un **Mac con Xcode 15 o posterior** y una cuenta de Apple (gratuita para tu propio iPhone, de pago para TestFlight/App Store).

```bash
open NavegadoriPhone/NavegadorMovil.xcodeproj
```

En Xcode: elige el target **NavegadorMovil** → pestaña **Signing & Capabilities** → activa *Automatically manage signing* y elige tu **Team** → selecciona tu iPhone (o un simulador) → **Run** (⌘R). Si el identificador `com.navegadormovil.iphone` no está disponible, cámbialo por uno tuyo.

El flujo completo (modo desarrollador, firma, exportar un `.ipa`) está en [`NavegadoriPhone/README.md`](NavegadoriPhone/README.md).

## Probar la web en local

```powershell
python -m http.server 8080 -d SitioWeb
```

Abre <http://localhost:8080/>. No uses `file://` si quieres probar el service worker o el modo sin conexión.

## Verificación y pruebas

```bash
# Verificación estática de la web (60 comprobaciones)
python SitioWeb/verificar_sitio.py

# Verificación estática del proyecto de iPhone (90 con tree-sitter/openstep-parser; 69 sin ellos)
python NavegadoriPhone/verificar_proyecto.py

# Pruebas unitarias de la app de PC (60 pruebas; requieren PySide6)
cd NavegadorMovil
.\.venv\Scripts\python.exe -m unittest discover -s tests -t .
```

La integración continua de GitHub Actions ejecuta estas comprobaciones en cada push:

- `.github/workflows/verificar.yml`: verificación estática de web e iPhone y pruebas unitarias de PC.
- `.github/workflows/ios-build.yml`: compila el proyecto de iPhone para el simulador con `xcodebuild` en un runner macOS (sin firma), para detectar errores de compilación sin necesitar un Mac propio. **Compilación superada el 25/12/2026** (Xcode de GitHub Actions, SDK `iphonesimulator`).
- `.github/workflows/programado.yml`: todos los lunes a las 09:00 UTC ejecuta las verificaciones y `SitioWeb/herramientas/comprobar_version.py`. Si hay una release más nueva que la web, el workflow falla con un aviso claro (GitHub manda la notificación al propietario) para actualizar la web y volver a publicar. También se puede lanzar a mano con *Run workflow*.

## Seguridad y privacidad

- La lista de bloqueo integrada es una **selección mantenida a mano de 44 dominios** (DoubleClick, Google Analytics/Tag Manager, Criteo, Taboola, Hotjar, Mixpanel, píxeles sociales…), no una lista EasyList completa. Bloquea el dominio y sus subdominios.
- «HTTPS obligatorio» redirige las navegaciones principales `http://` de sitios públicos a `https://`; no reescribe los subrecursos `http://` ni toca `localhost`, `*.local`, `*.internal` o direcciones IP.
- Las cabeceras `DNT` y `Sec-GPC` son una petición voluntaria: muchos sitios las ignoran. En iPhone, WebKit no permite cabeceras globales; se aplican como propiedades JavaScript (`navigator.doNotTrack` y `navigator.globalPrivacyControl`).
- En la web oficial no hay cookies, analítica, anuncios ni recursos de terceros: solo preferencias en `localStorage` y caché sin conexión.
- Los permisos de cámara, micrófono, ubicación, notificaciones o portapapeles se piden siempre al usuario y se recuerdan solo si se elige «Permitir siempre» (nunca en pestañas privadas).
- El paquete de PC no está firmado con un certificado de pago: SmartScreen puede pedir confirmación al descargarlo o ejecutarlo.

## Lo que este proyecto no es

- No es un navegador basado en Chromium para iPhone: usa WebKit (`WKWebView`), como exige iOS.
- No bloquea anuncios servidos desde el mismo dominio del sitio ni oculta huecos publicitarios.
- No sustituye a un antivirus ni a una VPN.
- No incluye un `.ipa` firmado ni credenciales de desarrollador de Apple.
- No tiene servidor propio, cuentas de usuario ni sincronización en la nube.

## Comentarios, sugerencias y contacto

En la app de PC (portada → **Comentarios**, menú ⋮ → *Comentarios y sugerencias*, o Ajustes → *Acerca de*) y en la app de iPhone (menú ⋮ → *Comentarios y sugerencias*, Ajustes → *Acerca de* o el enlace de la página de inicio) puedes escribir un comentario, guardarlo en tu dispositivo o enviarlo por correo a **am4437612@gmail.com**. También puedes escribir directamente a ese correo o dejar un comentario en [YouTube](https://www.youtube.com/@NavegadorMovil).

## Licencia

[MIT](LICENSE) © 2026 Navegador Móvil
