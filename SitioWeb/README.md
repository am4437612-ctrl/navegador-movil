# Sitio web de Navegador Móvil

Web pública y funcional del proyecto **Navegador Móvil**: una página estática, sin dependencias externas, que sirve como presentación oficial y como página de inicio útil para cualquier persona.

- **PC 1.2.0** · **iPhone 1.2.0**
- HTML, CSS y JavaScript propios. Sin frameworks, sin CDN, sin fuentes remotas, sin analítica y sin cookies.
- Funciona con cualquier hosting estático (Netlify, Cloudflare Pages, GitHub Pages, un servidor propio…).

| Portada (escritorio) | Apps (escritorio) | Seguridad (escritorio) | Portada (móvil) |
| :---: | :---: | :---: | :---: |
| ![Portada](docs/portada_escritorio.png) | ![Apps](docs/apps_escritorio.png) | ![Seguridad](docs/seguridad_escritorio.png) | ![Portada móvil](docs/portada_movil.png) |

## Qué hace de verdad

No es una maqueta: todo lo siguiente funciona en el navegador del visitante.

- **Buscador real** con 6 motores (Google, DuckDuckGo, Bing, Brave, Startpage y Ecosia). Entiende direcciones (`ejemplo.com`, `https://…`, `localhost:8000`) y frases; abre el resultado en una pestaña nueva. Recuerda el motor elegido en `localStorage`.
- **Lanzador de 37 apps en 9 categorías**, generado desde el mismo catálogo que la app de PC. Tiene búsqueda sin acentos, filtros por categoría, enlaces reales a cada servicio y un botón de estrella para fijar o quitar apps de **Mis apps** (se guarda en `localStorage`).
- **Comprobador de dominios**: indica si un dominio o subdominio está entre los 44 rastreadores de la lista integrada del navegador o en la lista personalizada del visitante. Permite añadir dominios propios, quitarlos y vaciar la lista; todo ocurre en el navegador, sin enviar datos a ningún servidor.
- **Contador de descargas real**: consulta la API pública de GitHub Releases y suma las descargas de los ZIP de PC e iPhone de todas las versiones publicadas. Muestra el total, el desglose PC/iPhone y la última versión; guarda la respuesta 10 minutos en `localStorage` (`nm-descargas`) para no repetir la consulta y, si GitHub falla, usa el último dato guardado.
- **Notificador de nuevas versiones**: compara la última versión de GitHub con la versión de la web. Si hay una nueva, muestra un aviso arriba con enlace a las notas de la versión y, si el visitante lo activa y concede permiso, lanza una notificación local del navegador (`nm-avisos`, `nm-aviso-version`). Incluye el botón «Comprobar ahora».
- **Lista de versiones** (`#novedades`): historial de cambios 1.2.0, 1.1.0 y 1.0.0 con enlace a GitHub Releases, y acceso a la lista de reproducción **Guías y novedades de Navegador Móvil**: <https://www.youtube.com/playlist?list=PLayUK0hueDnk>. Si hay una versión más nueva publicada en GitHub, se añade automáticamente al principio de la lista con su fecha y sus notas en texto plano, sin HTML, para que no se quede desactualizada.
- **Canal de YouTube:** <https://www.youtube.com/@NavegadorMovil>, enlazado en el pie de página, en la descripción del canal y en `sameAs` del JSON-LD de la web.
- **Contacto privado en PC, iPhone y web:** correo `am4437612@gmail.com` en la pregunta frecuente «¿Cómo puedo escribirte al privado?», en el pie de página («Escríbeme al privado») y en la página de Privacidad. En la app de PC está en el panel Comentarios y en Ajustes → Acerca de; en la app de iPhone (1.2.0), en el panel Comentarios del menú ⋮, en Ajustes → Acerca de y en el enlace de la página de inicio.
- **Tema claro y oscuro** con preferencia del sistema y selector manual; la elección se recuerda.
- **Diseño adaptable** a móvil, tableta y escritorio, con navegación accesible, foco visible, `prefers-reduced-motion` y enlace para saltar al contenido.
- **PWA instalable**: manifiesto, iconos, service worker con caché de los archivos estáticos y funcionamiento sin conexión una vez cargada. Las descargas grandes nunca se guardan en la caché del service worker.
- **Descargas reales**:
  - `NavegadorMovil-PC-1.2.0.zip` — 158.081.311 bytes · SHA-256 `4ddb21a84ecc8344112362d814a337587d8e7b9b8f5ce1c85e38409526ce4a5e`. Incluye el panel Comentarios y sugerencias (recompilado el 25/12/2026). Se descarga desde GitHub Releases: <https://github.com/am4437612-ctrl/navegador-movil/releases/download/v1.2.0/NavegadorMovil-PC-1.2.0.zip> (código en <https://github.com/am4437612-ctrl/navegador-movil>; la copia original está en `../NavegadorMovil/dist/`).
  - `descargas/NavegadorMovil-iPhone-1.2.0-fuente.zip` — 239.636 bytes · SHA-256 `4afd8c97849d9b409b6500616aa4d4f9f09ef43eb87b78c57e77b674f65a63fc`. Incluye el proyecto Xcode 1.2.0 con el apartado Comentarios y sugerencias (14 archivos Swift, sin compilar en Xcode desde Windows).
  - `descargas/SHA256SUMS.txt` con ambas sumas.
- Página de **Privacidad** (`privacidad.html`) y **404** propia (`404.html`).

## Ver en local

Desde la carpeta que contiene `NavegadorMovil/` y `SitioWeb/`:

```powershell
python -m http.server 8080 -d SitioWeb
```

Abre `http://localhost:8080/`. También puedes usar el Python del proyecto:

```powershell
NavegadorMovil\.venv\Scripts\python.exe -m http.server 8080 -d SitioWeb
```

No abras `index.html` con doble clic (`file://`) si quieres probar el service worker o el modo sin conexión: el resto de funciones sí funcionan así.

## Publicación actual

- **URL pública:** <https://navegador-movil.beacon.host>
- **Alojamiento del sitio:** [Beacon.host](https://beacon.host). El sitio ya está **reclamado** (`ownerId` presente y `expiresAt: null`), así que la URL no caduca. El token de gestión sigue guardado en `.beacon/publish.json`, un directorio oculto que no se publica y que permite actualizar el mismo enlace con `publish.py`.
- **Paquete de PC:** alojado en **GitHub Releases** (enlace permanente): <https://github.com/am4437612-ctrl/navegador-movil/releases/download/v1.2.0/NavegadorMovil-PC-1.2.0.zip> (158.081.311 bytes; SHA-256 `4ddb21a84ecc8344112362d814a337587d8e7b9b8f5ce1c85e38409526ce4a5e`; incluye el panel Comentarios y sugerencias). Los enlaces anteriores de Gofile (`gJCPklnV`, `WUGTJNlX`) quedan obsoletos; sus metadatos siguen en `.beacon/gofile-pc.json` (no se publica). La copia original está en `../NavegadorMovil/dist/NavegadorMovil-PC-1.2.0.zip`.
- **Repositorio en GitHub:** <https://github.com/am4437612-ctrl/navegador-movil>. Incluye el código de PC, iPhone, web y promoción, la Release v1.2.0 con los dos ZIP y CI (verificación estática, pruebas de PC y compilación del proyecto de iPhone con `xcodebuild` en macOS).
- **Resto del sitio** (HTML, CSS, JS, iconos, páginas y ZIP de iPhone): servido por Beacon.host en la URL pública.

### Indexación en Google

El sitio está preparado para Google:

- `sitemap.xml` con la portada y la página de privacidad, declarado en `robots.txt`.
- URL canónica, `og:url`, `og:image` absoluta y metadatos de Twitter.
- Datos estructurados JSON-LD: `WebSite`, `SoftwareApplication` (versión, sistemas, descarga y licencia gratuita) y `FAQPage`.

**Estado de la indexación:** Beacon.host mantiene `X-Robots-Tag: noindex` en los sitios reclamados durante un periodo de confianza de dos semanas. La API del sitio devuelve `searchIndexing: "pending"` y `searchIndexingFrom: "2027-01-08T20:45:30Z"`: hasta el **8 de enero de 2027 a las 20:45 UTC**, Google no indexará el sitio aunque lo rastree (el `robots.txt` propio ya permite el rastreo y anuncia el sitemap). Pasada esa fecha, el `noindex` desaparece automáticamente y Google puede indexarlo por su cuenta; suele tardar días o semanas.

Para acelerar la indexación cuando llegue la fecha:

1. Comprueba que la cabecera ya no está: `curl.exe -sI https://navegador-movil.beacon.host/ | findstr /I "robots"` no debe mostrar `noindex`.
2. Entra en [Google Search Console](https://search.google.com/search-console) con tu cuenta de Google y añade una propiedad de tipo **Prefijo de URL**: `https://navegador-movil.beacon.host/`.
3. Verifica la propiedad con un archivo HTML o una etiqueta meta de Google (si me pasas el código de verificación o acceso, lo añado y vuelvo a publicar).
4. Envía el sitemap `https://navegador-movil.beacon.host/sitemap.xml` y usa **Inspección de URL → Solicitar indexación**.

No existe una forma anónima de enviar un sitio a Google sin una cuenta de Search Console; hasta el 8/1/2027 el `noindex` de Beacon impide que aparezca igualmente.

### Volver a publicar cambios en la misma URL

Desde `SitioWeb/`, con `.beacon/publish.json` presente (contiene el token de la página):

```powershell
curl.exe -fsSL https://beacon.host/publish.py -o "$env:TEMP\beacon_publish.py"
..\NavegadorMovil\.venv\Scripts\python.exe "$env:TEMP\beacon_publish.py" . navegador-movil
```

Solo se suben los archivos que cambian y la URL se mantiene. Si ejecutas el script en otra carpeta o sin `.beacon/publish.json`, se creará un sitio nuevo con otra URL.

### Mudar el sitio a otro hosting o dominio propio

1. Sube el contenido de `SitioWeb/` a un hosting estático (Netlify, Cloudflare Pages, GitHub Pages, servidor propio…). El sitio pesa ~1,5 MB más el ZIP de iPhone; el paquete de PC no está en la carpeta.
2. Si cambias el enlace del paquete de PC, actualiza el `href` del botón en `index.html` y las constantes `ENLACE_PC` y `HASH_PC` de `verificar_sitio.py`.
3. Conecta tu dominio en el panel del hosting. El correo de contacto privado ya está puesto en la web (FAQ, pie de página y Política de privacidad): `am4437612@gmail.com` (también en `browser/config.py` de la app de PC); si cambias de correo, actualízalo en esos tres sitios (`index.html`, `privacidad.html` y `NavegadorMovil/browser/config.py`). Cuando tengas dominio, cambia `og:image` por la URL absoluta de `assets/og.png` para que las redes sociales muestren la vista previa.
4. Comprueba que `https://tu-dominio/` carga con HTTPS para que el service worker y la instalación como PWA funcionen.

> La web se publicó con Beacon.host; el código y las descargas están en GitHub (<https://github.com/am4437612-ctrl/navegador-movil>). Para usar un dominio propio, conecta el dominio en el hosting que elijas o en Beacon Plus.

## Estructura

```
SitioWeb/
├── index.html                  Portada, buscador, apps, seguridad, descargas y FAQ
├── privacidad.html             Política de privacidad del sitio
├── 404.html                    Página no encontrada
├── manifest.webmanifest        Manifiesto PWA
├── sw.js                       Service worker (caché sin conexión)
├── robots.txt                  Permite el rastreo y declara el sitemap
├── sitemap.xml                 Mapa del sitio para buscadores
├── css/estilos.css             Estilos claros/oscuros y adaptables
├── js/datos.js                 Generado: 37 apps, 6 buscadores, 44 rastreadores
├── js/app.js                   Buscador, apps, comprobador, tema, PWA, contador y notificador
├── assets/                     Logo SVG, iconos PNG y og.png
├── descargas/                  ZIP fuente de iPhone y SHA256SUMS.txt (el ZIP de PC está en GitHub Releases)
├── docs/                       Capturas para esta documentación
├── herramientas/
│   ├── generar_datos.py        Regenera js/datos.js desde la app de PC
│   ├── generar_iconos.py       Regenera iconos y og.png con PySide6
│   └── comprobar_version.py    Compara la versión de la web con la última release de GitHub
├── verificar_sitio.py          Verificación estática del sitio
└── README.md
```

## Regenerar datos e iconos

Los datos se leen de `NavegadorMovil/browser/config.py`, `security.py` y `NavegadoriPhone/Info.plist`; no se editan a mano en `datos.js`.

```powershell
python SitioWeb\herramientas\generar_datos.py
NavegadorMovil\.venv\Scripts\python.exe SitioWeb\herramientas\generar_iconos.py
```

Si cambia la versión de PC o de iPhone, actualiza también los nombres de los ZIP en `index.html`, `descargas/`, el README y vuelve a ejecutar la verificación.

## Revisión periódica

La web se actualiza sola en dos sentidos:

- **En vivo:** el contador de descargas, el notificador de nueva versión y la entrada de la última versión en la lista de versiones leen directamente la API de GitHub Releases cada vez que se abre la página. En cuanto se publique una release nueva en GitHub, los visitantes verán el aviso y las notas sin tocar la web.
- **Cada lunes a las 09:00 UTC:** el workflow `Revisión periódica` (`.github/workflows/programado.yml` en el repositorio) ejecuta las verificaciones estáticas de web e iPhone y `herramientas/comprobar_version.py`. Si hay una release más nueva que la versión de la web, el workflow termina en rojo con el aviso «Hay una versión nueva en GitHub» en el resumen, para que el responsable actualice los textos fijos, las capturas y los datos y vuelva a publicar.

También se ejecuta a mano con `python SitioWeb/herramientas/comprobar_version.py` (devuelve 0 si la web está al día, 1 si hay versión nueva y 2 si falla la consulta) o desde GitHub → Actions → «Revisión periódica» → Run workflow.

## Verificación

```powershell
python SitioWeb\verificar_sitio.py
```

Comprueba archivos, paridad exacta del catálogo y los rastreadores con la app de PC, HTML en español y accesible, ausencia de recursos externos, enlaces locales, SEO (canonical, JSON-LD, sitemap y robots), manifiesto, iconos, service worker, integridad del ZIP de iPhone y sumas SHA-256. En total son 60 comprobaciones.

Además se probó con un navegador real (Qt WebEngine) en local:

- 37 apps en el catálogo y 8 fijadas por defecto; búsqueda de «whatsapp» → 1 resultado; categoría «Viajes» → 3 apps;
- fijar y desfijar una app actualiza **Mis apps** y `localStorage`;
- buscador: «hola mundo» → DuckDuckGo; `ejemplo.com` → `https://ejemplo.com/`; `http://localhost:8000/prueba` se respeta tal cual;
- comprobador: `sub.doubleclick.net` → bloqueado por la lista integrada; `example.com` → libre; añadir a la lista personalizada → bloqueado; dominio inválido → aviso; vaciar lista → 0 elementos;
- cambio de tema claro/oscuro persistente, páginas de privacidad y 404, y sin desbordamiento horizontal en móvil (390 px);
- service worker registrado en `http://127.0.0.1`, recursos en caché y recarga completa de la página con el servidor detenido (37 apps visibles sin conexión);
- contador de descargas con la API real de GitHub (total, PC, iPhone y última versión), estado «Estás al día» y caché en `localStorage`;
- notificador probado simulando la versión 1.2.1: aviso superior con enlace a novedades, estado «Nueva versión disponible», recuento actualizado, cierre con el botón y recordatorio en `localStorage`; también se comprobó el mensaje de error cuando GitHub no responde.

## Notas de privacidad del sitio

- No hay cookies, analítica ni píxeles publicitarios, y no se cargan scripts, fuentes, estilos ni imágenes de terceros.
- Lo único que se guarda son preferencias en `localStorage`: `nm-tema`, `nm-motor`, `nm-fijadas`, `nm-bloqueos`, `nm-descargas` (última respuesta de GitHub Releases), `nm-avisos` y `nm-aviso-version` (preferencias del notificador).
- Para el contador de descargas y el aviso de nueva versión, el navegador consulta la API pública de GitHub (`api.github.com/repos/am4437612-ctrl/navegador-movil/releases`). Es una petición directa del navegador a GitHub, que recibe la IP y los datos técnicos habituales de la conexión; no se envía ningún otro dato. La página de privacidad lo explica en detalle.
- El buscador abre la web elegida en una pestaña nueva; el comprobador de dominios se ejecuta íntegramente en el navegador.
- La página de privacidad lo explica en detalle para cualquier visitante.

## Enlaces al proyecto

- App de PC y documentación técnica: `NavegadorMovil/README.md`
- Proyecto iPhone (Xcode): `NavegadoriPhone/README.md`
- Web oficial: <https://navegador-movil.beacon.host> (alojada en Beacon.host; ver [Publicación actual](#publicación-actual)).
