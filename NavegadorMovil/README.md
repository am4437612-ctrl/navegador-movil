# Navegador Móvil

Un navegador web de escritorio con aspecto y manejo de navegador de teléfono, construido con **Python + PySide6 (Qt WebEngine / Chromium)**. No es una maqueta: carga páginas reales, ejecuta JavaScript y guarda historial, marcadores, descargas y ajustes.

La interfaz está pensada para una ventana estrecha (412 × 892 px por defecto, como un móvil) con barra de direcciones, barra de navegación inferior, pestañas, modo privado, paneles a pantalla completa y gestos visuales de aplicación móvil. Todos los textos, diálogos y avisos están en español. La versión actual es la **1.2.0**, con la portada y la interfaz renovadas.

La web pública del proyecto (buscador, lanzador de apps, comprobador de rastreadores y descargas) está en la carpeta hermana [`SitioWeb/`](../SitioWeb/README.md).

| Página de inicio | Modo privado | Apps | Seguridad |
| :---: | :---: | :---: | :---: |
| ![Página de inicio](docs/captura_inicio.png) | ![Modo privado](docs/captura_privada.png) | ![Catálogo de apps](docs/captura_apps.png) | ![Panel de seguridad](docs/captura_seguridad.png) |

| Comentarios (contacto privado) | Comentarios guardados |
| :---: | :---: |
| ![Panel de comentarios](docs/captura_comentarios.png) | ![Comentarios guardados](docs/captura_comentarios_lista.png) |

> **¿Solo quieres usarlo en Windows sin instalar Python?** Ya está empaquetado: versión portable en `dist\NavegadorMovil\NavegadorMovil.exe`, paquete con instalador en `dist\NavegadorMovil-PC-1.2.0.zip` y copia instalada en este equipo con acceso directo en el escritorio y el menú Inicio (`%LOCALAPPDATA%\Programs\NavegadorMovil`). En este equipo la copia instalada es la **1.2.0** y funciona con el código fuente y su propio entorno Python dentro de la carpeta instalada (los accesos directos ya apuntan a ella), porque Smart App Control bloquea el `.exe` nuevo sin firmar (ver [Smart App Control](#recompilar-la-aplicación-de-pc)); el paquete con `.exe` sirve para otros PC sin ese bloqueo. Más detalles en [Aplicación para PC](#aplicación-para-pc-sin-python).

## Características

- **Navegación real** con Chromium (Qt WebEngine): HTTPS, JavaScript, cookies, almacenamiento local, PDF visor integrado, pantalla completa HTML5 y ventanas emergentes (`target="_blank"`, `window.open`).
- **Barra de direcciones inteligente**: si escribes una dirección (`ejemplo.com`, `https://…`, `localhost:8000`) navega; si escribes cualquier otra cosa, busca con el motor elegido. El botón de estrella añade o quita marcadores y el icono de la izquierda indica el estado de seguridad (candado en HTTPS, globo en HTTP) y abre el panel de seguridad al pulsarlo.
- **Seguridad funcional** (ver [Seguridad](#seguridad-funcional)): bloqueo real de anuncios y rastreadores conocidos (DoubleClick, Google Analytics, Tag Manager, Criteo, Facebook, Taboola…), lista de bloqueo propia por dominio, HTTPS obligatorio para sitios públicos, cabeceras Do Not Track / Global Privacy Control, permisos por sitio recordados («Permitir siempre» / «Bloquear siempre») con posibilidad de revocarlos, y borrado de cookies y caché al salir. Todo se aplica al perfil normal y al privado.
- **Página de inicio renovada (1.2.0)**: portada con degradado de marca, buscador y **chips de privacidad en tiempo real** (rastreadores, HTTPS y DNT/GPC según los ajustes activos), accesos rápidos a Historial, Marcadores, Descargas, Seguridad y **Comentarios**, tarjeta de **Mis apps** con contador de fijadas y tarjeta de Recientes. Debajo hay un enlace directo «¿Sugerencias? Escríbeme al privado». En pestañas privadas cambia a tonos violetas, muestra «Sin historial / Cookies / Al cerrar» y un aviso de navegación privada.
- **Comentarios y sugerencias (contacto privado)**: panel propio con la tarjeta «Escríbeme al privado» (correo `am4437612@gmail.com`, botones para escribir o copiar el correo), formulario de comentario (tipo, texto de hasta 2000 caracteres y contacto opcional) y lista de comentarios guardados. «Enviar por correo» guarda el comentario y abre tu aplicación de correo con destinatario, asunto y cuerpo ya escritos; si no hay aplicación de correo, copia el mensaje al portapapeles. Los comentarios se guardan solo en este dispositivo hasta que tú los envíes.
- **Barra inferior con estado activo**: el botón Inicio se resalta cuando estás en la portada; búsqueda con anillo de foco, tarjetas redondeadas y iconos SVG propios en toda la interfaz.
- **Catálogo de apps**: panel «Apps» con 37 servicios web organizados en 9 categorías (Buscadores, Redes sociales, Mensajería, Vídeo y música, Compras, Productividad, Información, Viajes y Ocio), búsqueda, filtro por categoría, botón para fijar o quitar de Mis apps y formulario para crear apps personalizadas (nombre + dirección). Las apps personalizadas se pueden eliminar y se reflejan al instante en la página de inicio.
- **Pestañas**: crea, cambia, cierra y reabre pestañas; selector de pestañas con tarjetas y vista previa; hasta 15 pestañas normales se restauran al volver a abrir el navegador (las privadas nunca se guardan).
- **Modo privado**: perfil en memoria (sin registro en disco). Las pestañas privadas no guardan historial, no comparten cookies con las normales y al cerrar la última pestaña privada se borran sus cookies, caché y enlaces visitados.
- **Historial**: registro de páginas visitadas (solo cargas correctas en pestañas normales), agrupado por día, con búsqueda, borrado individual, borrado total y navegación a la página.
- **Marcadores**: guarda, quita, busca y abre marcadores; el título se actualiza al visitar la página.
- **Descargas**: gestor propio con progreso, pausa, reanudación, cancelación, reintento, abrir archivo, abrir carpeta y eliminar del listado. Los archivos se guardan en la carpeta de descargas del usuario.
- **Buscar en la página** con contador de coincidencias («1 de 3»), anterior/siguiente y resaltado.
- **Ajustes**: motor de búsqueda (Google, DuckDuckGo, Bing, Brave, Startpage, Ecosia), página de inicio (integrada o una URL), tema (claro, oscuro o según el sistema), versión de los sitios (móvil o escritorio), acceso directo al catálogo de apps y al panel de seguridad, borrar historial y borrar caché/cookies.
- **Agente de usuario móvil** por defecto (Android/Chrome) para recibir versiones táctiles; se puede cambiar a escritorio y las pestañas abiertas se recargan.
- **Diálogos y permisos en español**: `alert`, `confirm` y `prompt`; permisos de ubicación, cámara, micrófono, notificaciones, portapapeles, etc. con opciones «Permitir siempre», «Solo esta vez» y «Bloquear siempre»; avisos de certificados no válidos con opción de continuar o volver atrás.
- **Otros**: menú inferior tipo *bottom sheet*, zoom por pestaña (50 %–200 %), menú contextual en español, enlaces externos (`mailto:`, `tel:`, `whatsapp:`…) delegados al sistema, selección de archivos para subir, atajos de teclado y avisos flotantes (*toast*).

## Seguridad funcional

El panel **Seguridad** se abre pulsando el icono de seguridad de la barra de direcciones (candado en HTTPS, globo en HTTP, lupa en la página de inicio), desde el menú ⋮ → «Seguridad y permisos» o desde Ajustes → «Seguridad y permisos». Arriba se muestra el nivel de protección y cuántas solicitudes se han bloqueado en la sesión; debajo están los interruptores, la lista de bloqueo propia y los permisos recordados.

| Protección | Qué hace | Por defecto |
| --- | --- | --- |
| **Bloquear rastreadores y anuncios** | Un interceptor de red de Qt WebEngine (`QWebEngineUrlRequestInterceptor`) corta las peticiones a una lista integrada de anuncios, analítica y rastreadores conocidos (DoubleClick, Google Analytics/Tag Manager/AdServices, Criteo, Taboola, Outbrain, Hotjar, Mixpanel, Segment, Clarity, Amplitude, píxeles de Twitter/LinkedIn/TikTok…) y a sus subdominios, en ambos perfiles. | Activado |
| **HTTPS obligatorio** | Las navegaciones principales `http://` a sitios públicos se redirigen a `https://` antes de conectar. `localhost`, `*.localhost`, `*.local`, `*.internal` y direcciones IP quedan fuera para no romper servidores locales o de la red. | Activado |
| **Enviar Do Not Track** | Añade las cabeceras `DNT: 1` y `Sec-GPC: 1` (Global Privacy Control) a las peticiones http/https. | Activado |
| **Borrar cookies y caché al salir** | Al cerrar la aplicación se borran cookies, caché HTTP y enlaces visitados de los perfiles normal y privado, y se marca el perfil persistente para eliminarlo por completo (carpetas `perfil\` y `cache\`: almacenamiento local, IndexedDB, cookies y caché en disco) justo antes de abrir la app la próxima vez. No borra historial, marcadores, ajustes, apps ni permisos. | Desactivado |
| **Lista de bloqueo** | Añade dominios propios (`ejemplo.com`, `www.ejemplo.com`, `https://ejemplo.com/ruta` o con puerto); se normalizan sin `www.` y bloquean también sus subdominios. Tienen prioridad sobre la lista integrada y se quitan con la papelera. | Vacía |
| **Permisos de sitios** | Ubicación, cámara, micrófono, pantalla, notificaciones, portapapeles, fuentes o bloqueo del ratón: el diálogo ofrece «Permitir siempre», «Solo esta vez» y «Bloquear siempre». Las decisiones «siempre» se recuerdan por origen y permiso, se aplican sin volver a preguntar y se pueden revocar de una en una o todas. En pestañas privadas nunca se guardan decisiones. | Sin permisos |

Detalles de funcionamiento:

- Cuando se bloquea una petición se suma al contador de la sesión, se actualiza el icono de seguridad (el tooltip muestra el total) y aparece un aviso flotante como «Rastreador bloqueado: www.googletagmanager.com» o «Bloqueado por tu lista: ejemplo.com», como máximo una vez cada 3 segundos para no saturar.
- Al activar «HTTPS obligatorio» con una página `http://` pública abierta, la pestaña activa se recarga directamente en su versión `https://`.
- Si un sitio no ofrece HTTPS, la carga fallará con la página de error del navegador; puedes desactivar el interruptor temporalmente mientras lo necesites.
- **Alcance**: la lista integrada es una selección mantenida a mano (44 dominios) y no una lista EasyList completa; los anuncios servidos desde el mismo dominio del sitio o integrados en su HTML no se bloquean. El bloqueo y la redirección HTTPS se aplican a todas las peticiones http/https, pero no a otros esquemas.

## Catálogo de apps

- La página de inicio muestra **Mis apps** con las apps fijadas (8 por defecto: Google, Instagram, X, WhatsApp, YouTube, Mercado Libre, Gmail y Wikipedia) y el enlace «Más apps». Si no hay ninguna fijada ni historial, aparece un acceso «Añadir apps» que abre el catálogo.
- El panel **Apps** (menú ⋮ → «Apps», enlace «Más apps» de la página de inicio o Ajustes → «Catálogo de apps») reúne 37 servicios web en 9 categorías: Buscadores, Redes sociales, Mensajería, Vídeo y música, Compras, Productividad, Información, Viajes y Ocio. Tiene buscador por nombre, URL o categoría, filtro desplegable por categoría, contador («37 apps · 8 en Mis apps») y botón por fila para fijar o quitar de Mis apps; pulsar una fila abre la app en la pestaña activa.
- **Añadir app**: botón «Añadir app» en la cabecera del panel; pide nombre y dirección, valida ambos y crea la app ya fijada en la categoría «Personalizada». Las apps personalizadas se pueden eliminar con confirmación (botón de papelera); las del catálogo solo se pueden desfijar.
- Las apps del catálogo se siembran en la base de datos la primera vez y al actualizar desde una versión anterior; las decisiones de fijar/desfijar y las apps personalizadas se conservan.

## Comentarios y sugerencias

El panel **Comentarios** sirve para escribir al desarrollador en privado y para guardar sugerencias, errores o felicitaciones. Se abre desde tres sitios: el acceso rápido **Comentarios** o el enlace «¿Sugerencias? Escríbeme al privado» de la página de inicio, el menú ⋮ → «Comentarios y sugerencias» y Ajustes → «Acerca de» → «Comentarios y sugerencias».

| Zona | Qué hace |
| --- | --- |
| Tarjeta «Escríbeme al privado» | Muestra el correo de contacto `am4437612@gmail.com` (seleccionable) y la web y el canal de YouTube. «Escribir correo» abre el programa de correo del sistema con un mensaje nuevo dirigido a esa dirección; «Copiar correo» copia la dirección al portapapeles. |
| Escribe tu comentario | Tipo (Sugerencia, Error, Pregunta, Felicitación u Otro), texto de hasta 2000 caracteres con contador, contacto opcional para que te respondan y aviso si se intenta enviar vacío. |
| Guardar | Guarda el comentario en este dispositivo sin enviarlo. |
| Enviar por correo | Guarda el comentario y abre tu aplicación de correo con el destinatario, el asunto (`[Navegador Móvil] Tipo: resumen`) y el cuerpo ya escritos. Si el sistema no puede abrir el correo, copia el mensaje completo (Para / Asunto / cuerpo) al portapapeles y avisa. El comentario queda marcado como «Enviado por correo». |
| Tus comentarios | Lista de comentarios guardados con tipo, estado, fecha y contacto; cada uno se puede volver a enviar, copiar para pegarlo en un correo o eliminar. El botón «Borrar todos» de la cabecera vacía la lista con confirmación. |

Los comentarios se guardan en `datos.sqlite` (tabla `comments`) y **nunca salen del equipo por sí solos**: la app no tiene servidor ni telemetría; solo se envía lo que tú decidas enviar desde tu propio correo. No se borran con «Borrar caché y cookies» ni con «Borrar cookies y caché al salir»; para eliminarlos usa la papelera de cada uno o «Borrar todos».

## Requisitos

- Windows, Linux o macOS con entorno gráfico.
- Python 3.10 o superior (probado con **Python 3.12.8** en Windows).
- PySide6 6.8 o superior (probado con **PySide6 6.12.1**, que incluye Qt WebEngine). Se instala desde `requirements.txt`.

## Cómo ejecutarlo

### Opción rápida (Windows)

Haz doble clic en **`run.bat`**. El script:

1. Usa el entorno virtual `.venv` de la carpeta del proyecto.
2. Si no existe, lo crea e instala `requirements.txt`.
3. Abre la aplicación con `pythonw.exe` (sin ventana de consola).

### Opción manual

```powershell
cd NavegadorMovil
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

En Linux/macOS los comandos equivalentes son `python3 -m venv .venv`, `.venv/bin/pip install -r requirements.txt` y `.venv/bin/python main.py`.

> La primera ejecución de Qt WebEngine puede tardar unos segundos en inicializar Chromium. Si el equipo no tiene aceleración gráfica disponible, la aplicación sigue funcionando con renderizado por software.

## Aplicación para PC (sin Python)

La aplicación también está empaquetada como programa de Windows con **PyInstaller**: no necesita Python, `.venv` ni `run.bat` en el equipo donde se usa.

| Archivo | Qué es |
| --- | --- |
| `dist\NavegadorMovil-PC-1.2.0.zip` | Paquete para llevar a otro PC (150,8 MB): instalador + copia portable + `LEEME.txt`. Incluye el panel Comentarios y sugerencias. |
| `dist\NavegadorMovil\NavegadorMovil.exe` | Versión portable 1.2.0 ya descomprimida (doble clic, sin instalar). |
| `%LOCALAPPDATA%\Programs\NavegadorMovil\` | Copia instalada en este equipo (1.2.0): código fuente, `browser\`, `assets\` y su `.venv`, con accesos directos en el escritorio y el menú Inicio. En este PC no se usa el `.exe` empaquetado porque Smart App Control lo bloquea. |
| `instalador\` | Fuentes del instalador: `instalar.bat`, `desinstalar.bat`, `accesos.ps1` y `LEEME.txt`. |
| `build_pc.py` | Genera el icono, compila con PyInstaller, recorta lo no usado y crea el ZIP. |

> **Paquete publicado:** el ZIP `NavegadorMovil-PC-1.2.0.zip` (158.081.311 bytes; SHA-256 `4ddb21a84ecc8344112362d814a337587d8e7b9b8f5ce1c85e38409526ce4a5e`) ya incluye el panel **Comentarios y sugerencias** y está alojado en **GitHub Releases**: <https://github.com/am4437612-ctrl/navegador-movil/releases/download/v1.2.0/NavegadorMovil-PC-1.2.0.zip>. Repositorio y notas de la versión: <https://github.com/am4437612-ctrl/navegador-movil/releases/tag/v1.2.0>. La copia local está en `dist\NavegadorMovil-PC-1.2.0.zip`.

### Instalar en este u otro PC

1. Descomprime el ZIP completo en una carpeta.
2. Haz doble clic en **`Instalar Navegador Movil.bat`**. No pide administrador: se instala solo para el usuario actual en `%LOCALAPPDATA%\Programs\NavegadorMovil`.
3. Crea los accesos directos «Navegador Móvil» (escritorio y menú Inicio), registra la app en Configuración → Aplicaciones → Aplicaciones instaladas y la abre.
4. Para desinstalar: **`Desinstalar Navegador Movil.bat`** (en el ZIP, en el menú Inicio o en Configuración → Aplicaciones). Pregunta si quieres conservar o borrar el historial, los marcadores y los ajustes.

Para usarla sin instalar nada: abre `NavegadorMovil\NavegadorMovil.exe` dentro del ZIP descomprimido o de `dist\`. La versión empaquetada comparte los mismos datos (`%APPDATA%\NavegadorMovil`) que `run.bat`.

### Recompilar la aplicación de PC

```powershell
cd NavegadorMovil
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt   # solo la primera vez (PyInstaller)
.\.venv\Scripts\python.exe build_pc.py
```

`build_pc.py` dibuja el icono desde el logotipo de la app (`assets\NavegadorMovil.ico`), ejecuta PyInstaller en modo ventana con los metadatos de `assets\version_info.txt`, **depura** la carpeta resultante (quita Quick3D, Gráficas, Multimedia, traducciones de otros idiomas y recursos de depuración de Chromium: de 562 MB a 376 MB) y empaqueta el ZIP con el instalador.

> El `.exe` no está firmado con un certificado de pago: si el ZIP se descarga desde Internet, SmartScreen puede avisar; elige «Más información» → «Ejecutar de todas formas». Si el equipo tiene **Smart App Control** activo (como este), Windows puede bloquear directamente un `.exe` nuevo sin firma aunque sea una compilación propia. Por eso, en este equipo la copia instalada se actualizó a la **1.2.0** con el código fuente y un `.venv` copiado dentro de `%LOCALAPPDATA%\Programs\NavegadorMovil`: los accesos directos ejecutan `.venv\Scripts\pythonw.exe` con `main.py`, la entrada de «Aplicaciones instaladas» indica 1.2.0 y el desinstalador detiene también esos procesos. El `.exe` 1.2.0 del ZIP sigue bloqueado aquí; para usar el ejecutable en un PC con Smart App Control haría falta firmarlo (o desactivar esa protección, que es irreversible sin reinstalar Windows), mientras que en un PC sin ese bloqueo el instalador del ZIP funciona de forma normal.

### Sitio web público

La carpeta hermana `../SitioWeb/` contiene la web real del proyecto, publicada en **<https://navegador-movil.beacon.host>**: buscador con 6 motores, lanzador de las 37 apps, comprobador de los 44 dominios de rastreo, descargas de PC e iPhone, contador de descargas de GitHub, notificador de nuevas versiones, lista de versiones, FAQ, privacidad y PWA sin conexión. El sitio está alojado en Beacon.host (reclamado y sin caducidad) y el paquete de PC se descarga desde GitHub Releases (<https://github.com/am4437612-ctrl/navegador-movil>); el detalle y las instrucciones para actualizarla están en `../SitioWeb/README.md`. En local se prueba con `python -m http.server 8080 -d ..\SitioWeb`.

## Uso diario

| Zona | Qué hace |
| --- | --- |
| Barra superior | Escribir dirección o búsqueda y pulsar Intro. Icono de seguridad (abre el panel Seguridad), estrella de marcadores y botón de recargar/detener (mientras carga muestra una X). |
| Barra inferior | Atrás, adelante, inicio, contador de pestañas (abre el selector de pestañas) y menú. |
| Menú (⋮) | Nueva pestaña, nueva privada, historial, marcadores, descargas, añadir/quitar marcador, buscar en la página, copiar enlace, Apps, Seguridad y permisos, Comentarios y sugerencias, interruptor «Sitio de escritorio» y configuración. |
| Página de inicio | Portada con buscador, chips de privacidad, accesos rápidos (Historial, Marcadores, Descargas, Seguridad, Comentarios), Mis apps con contador, Recientes y enlace «¿Sugerencias? Escríbeme al privado». El botón Inicio vuelve a la portada o a la página configurada. |
| Panel Apps | Catálogo de 37 apps con búsqueda y categorías; fijar/quitar de Mis apps, añadir apps personalizadas y abrirlas. |
| Panel Seguridad | Nivel de protección, contador de bloqueos, bloqueo de rastreadores, HTTPS obligatorio, Do Not Track, borrado al salir, lista de bloqueo propia y permisos de sitios. |
| Panel Comentarios | Contacto privado por correo (`am4437612@gmail.com`), formulario de comentario y sugerencias con envío por correo o guardado local. |
| Ajustes | Motor de búsqueda, dirección de inicio («inicio» o URL), catálogo de apps, tema, versión de sitios, seguridad y permisos, borrado de datos y «Acerca de» con acceso a Comentarios y el correo de contacto. |

Las pestañas privadas se distinguen por un fondo violáceo en la página de inicio y en la barra de direcciones, y por el icono de incógnito.

### Atajos de teclado

| Atajo | Acción |
| --- | --- |
| `Ctrl+T` | Nueva pestaña |
| `Ctrl+Shift+N` | Nueva pestaña privada |
| `Ctrl+W` | Cerrar pestaña activa |
| `Ctrl+Shift+T` | Reabrir la última pestaña cerrada |
| `Ctrl+Tab` / `Ctrl+Shift+Tab` | Pestaña siguiente / anterior |
| `Ctrl+L` | Ir a la barra de direcciones (selecciona el texto) |
| `Ctrl+R` o `F5` | Recargar / detener carga |
| `Alt+←` / `Alt+→` | Atrás / adelante |
| `Ctrl+D` | Añadir o quitar marcador |
| `Ctrl+F` | Buscar en la página (`Intro` siguiente, `Mayús+Intro` anterior) |
| `Ctrl+H` | Historial |
| `Ctrl+B` | Marcadores |
| `Ctrl+J` | Descargas |
| `Ctrl+,` | Configuración |
| `Ctrl++` / `Ctrl+-` / `Ctrl+0` | Aumentar / reducir / restablecer el zoom |
| `Esc` | Cerrar búsqueda, panel, menú, selector de pestañas o salir de pantalla completa |

## Dónde se guardan los datos

- **Windows**: `%APPDATA%\NavegadorMovil\` (`datos.sqlite`, `perfil\`, `cache\`).
- **Linux**: `~/.local/share/NavegadorMovil/` (o `$XDG_DATA_HOME/NavegadorMovil`).
- **macOS**: `~/Library/Application Support/NavegadorMovil/`.

`datos.sqlite` contiene ajustes (incluidos los de seguridad y la lista de bloqueo), historial, marcadores, descargas, el catálogo de apps (`apps`), los permisos recordados por sitio (`site_permissions`), los comentarios y sugerencias (`comments`) y la sesión de pestañas. La carpeta `perfil` guarda cookies y almacenamiento del perfil normal; si «Borrar cookies y caché al salir» está activo, `perfil\` y `cache\` se eliminan al arrancar de nuevo. Los comentarios guardados no se borran con la caché ni con el historial: se eliminan desde el propio panel Comentarios.

Variables de entorno útiles:

- `NAVEGADOR_MOVIL_DATA`: cambia el directorio de datos (útil para pruebas o perfiles separados).
- `NAVEGADOR_MOVIL_DOWNLOADS`: cambia la carpeta de descargas (por defecto `~/Downloads`).
- `NAVEGADOR_MOVIL_DEBUG`: si está definida, muestra en consola los mensajes JavaScript de las páginas.

## Estructura del proyecto

```text
NavegadorMovil/
├─ main.py                 Punto de entrada (QApplication + MainWindow)
├─ run.bat                 Lanzador para Windows (crea .venv si falta)
├─ build_pc.py             Compila la aplicación de Windows (.exe) y el ZIP con instalador
├─ requirements.txt        Dependencia PySide6
├─ requirements-build.txt  Dependencia para compilar el .exe (PyInstaller)
├─ assets/
│  ├─ NavegadorMovil.ico   Icono del ejecutable (varias resoluciones)
│  └─ version_info.txt     Metadatos de versión del .exe
├─ instalador/
│  ├─ instalar.bat         Instalador para el usuario actual (sin administrador)
│  ├─ desinstalar.bat      Desinstalador
│  ├─ accesos.ps1          Copia, accesos directos y registro de desinstalación
│  └─ LEEME.txt            Instrucciones incluidas en el ZIP
├─ dist/
│  ├─ NavegadorMovil/      Aplicación portable (NavegadorMovil.exe + _internal)
│  └─ NavegadorMovil-PC-1.2.0.zip
├─ browser/
│  ├─ config.py            Constantes, agentes de usuario, motores de búsqueda, catálogo de apps y rutas
│  ├─ urlutils.py          Normalización de direcciones, búsqueda, formato de URL/fechas
│  ├─ storage.py           Base de datos SQLite (ajustes, historial, marcadores, descargas, apps, permisos)
│  ├─ theme.py             Paletas clara/oscura y hoja de estilos QSS completa
│  ├─ icons.py             Iconos SVG propios, avatares y miniaturas
│  ├─ widgets.py           Controles reutilizables, toast, diálogos de confirmación
│  ├─ webview.py           QWebEnginePage: popups, diálogos JS, permisos, archivos
│  ├─ downloads.py         Gestor de descargas
│  ├─ security.py          Interceptor de red (bloqueo, HTTPS, DNT) y panel Seguridad
│  ├─ apps.py              Panel Apps: catálogo, búsqueda, fijar apps y apps personalizadas
│  ├─ comments.py          Panel Comentarios: contacto privado por correo, formulario y comentarios locales
│  ├─ startpage.py         Portada integrada: hero, chips de privacidad, accesos rápidos, apps y recientes
│  ├─ overlays.py          Menú inferior y selector de pestañas
│  ├─ panels.py            Historial, marcadores, descargas y ajustes
│  └─ mainwindow.py        Ventana principal, pestañas, navegación, seguridad y coordinación
└─ tests/                  Pruebas unitarias (unittest): urlutils, errores, storage, security, apps
```

## Pruebas

Desde la carpeta `NavegadorMovil/`:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -t .
```

Las pruebas cubren normalización de direcciones y motores de búsqueda, base de datos (historial, marcadores, descargas, ajustes), sesión y clasificación de errores de red, y lo añadido en la versión 1.1.0: lógica de seguridad (coincidencia de dominios, lista de bloqueo propia, normalización de dominios, redirección HTTPS sin tocar hosts locales, cabeceras DNT/GPC), catálogo de apps (unicidad, categorías, apps por defecto), tabla `apps` (sincronización idempotente, fijar/desfijar, apps personalizadas) y permisos por sitio en la base de datos. En total son 60 pruebas (las 53 anteriores más 7 de `comments`: constantes de contacto, asunto, cuerpo, codificación de `mailto:`, texto para copiar y la tabla `comments`). La versión 1.2.0 mantiene esas pruebas y añade la renovación visual de la portada, el panel Comentarios y la web pública en `../SitioWeb/`.

Durante el desarrollo también se verificó la aplicación completa con pruebas funcionales de interfaz: carga de páginas locales y reales (`example.com`), navegación por enlaces y `history.pushState`, pestañas y ventanas emergentes, historial, marcadores, descargas, búsqueda en página, página de error, restauración de sesión entre procesos, modo privado, cambio de tema y de agente de usuario, confirmaciones, diálogos JavaScript nativos y avisos de certificados (`badssl.com`).

Para la **seguridad funcional** se hicieron pruebas de integración con Qt WebEngine real y un servidor HTTP local: una página con recursos de `www.googletagmanager.com` y `doubleclick.net` disparó el bloqueo de ambos; las cabeceras recibidas incluyeron `DNT: 1` y `Sec-GPC: 1`; un dominio añadido a la lista propia (`example.com`) quedó bloqueado en la siguiente carga; `http://example.com` se redirigió a `https://example.com/` y cargó; `http://127.0.0.1` no se redirigió; una petición de geolocalización con «Permitir siempre» guardó el permiso, no volvió a preguntar en la siguiente visita y se revocó desde el panel; y con «Borrar cookies y caché al salir» activo se ejecutó el borrado al cerrar la ventana. Las pruebas de interfaz del panel Apps (búsqueda, categorías, validaciones, app personalizada, fijar/desfijar, eliminar, apertura desde el menú y desde Ajustes) también pasaron, y se revisaron capturas de las pantallas nuevas en tema oscuro.

La **aplicación empaquetada** de la versión 1.0.0 se probó en este equipo antes de la actualización: arranque con su icono y título, navegación real a `example.com` escribiendo en la barra (Ctrl+L), registro en el historial y restauración de la pestaña al cerrar y reabrir el proceso. Del instalador se comprobó el ciclo completo **instalar → desinstalar (conservando datos) → reinstalar**: carpeta en `%LOCALAPPDATA%\Programs`, accesos directos del escritorio y del menú Inicio, entrada en «Aplicaciones instaladas» y borrado limpio.

El paquete **1.2.0** se compiló correctamente y se verificaron sus metadatos (versión 1.2.0 en el `.exe`), el instalador y el contenido del ZIP original (`158.066.524` bytes; SHA-256 `4307b853e39f32f538f1b84f1edab7bf6fb95e06d94231f4d2f0243cfd1bade1`). Tras añadir el panel **Comentarios y sugerencias** se volvió a compilar el paquete el 25/12/2026 (`158.081.311` bytes; SHA-256 `4ddb21a84ecc8344112362d814a337587d8e7b9b8f5ce1c85e38409526ce4a5e`), publicado en GitHub Releases: <https://github.com/am4437612-ctrl/navegador-movil/releases/download/v1.2.0/NavegadorMovil-PC-1.2.0.zip>. Sin embargo, en este equipo **Smart App Control** sigue bloqueando el ejecutable nuevo sin firma, por lo que no se pudieron repetir las pruebas funcionales dentro del `.exe` 1.2.0 (el código empaquetado es el mismo que pasó las 60 pruebas unitarias y las pruebas de interfaz del panel Comentarios). Para dejar actualizada la copia instalada en este PC se actualizó a la **1.2.0** ejecutada desde el código fuente con su `.venv` dentro de `%LOCALAPPDATA%\Programs\NavegadorMovil`; se comprobó el arranque mediante el acceso directo del escritorio (ventana «Navegador Móvil»), que la versión cargada es 1.2.0 y que los datos de `%APPDATA%\NavegadorMovil` se conservan.

La **interfaz 1.2.0** se validó con pruebas de interfaz sobre la aplicación real: portada en tema claro, oscuro y privado; chips de privacidad que cambian al activar o desactivar «Bloquear rastreadores»; accesos rápidos que abren Historial, Marcadores, Descargas, Seguridad y Comentarios. El panel **Comentarios** se probó en la aplicación real con una base temporal: guardar borrador, validación de texto vacío, recorte a 2000 caracteres, envío con `mailto:` simulado (se comprobó la URL generada, el estado «Enviado por correo» y el texto copiado al portapapeles) y capturas en tema claro y oscuro (`docs/captura_comentarios.png` y `docs/captura_comentarios_lista.png`). El **sitio web** (`../SitioWeb/`) se comprobó con `verificar_sitio.py` y en un navegador real Qt WebEngine: buscador con DuckDuckGo y direcciones, filtros y estrella de las 37 apps, comprobador de rastreadores con lista personalizada, temas claros/oscuros, diseño móvil sin desbordamiento horizontal y recarga sin conexión mediante service worker. Está publicado en <https://navegador-movil.beacon.host>; el código y el paquete de PC están en GitHub (<https://github.com/am4437612-ctrl/navegador-movil>) y el resto de la web en Beacon.host (ver `../SitioWeb/README.md`).

## Notas técnicas y limitaciones

- Es una aplicación de escritorio para Windows/Linux/macOS; no genera un APK de Android. La ventana imita el tamaño y la disposición de un teléfono.
- La interfaz usa el estilo `Fusion` con una hoja de estilos propia para verse igual en todos los sistemas.
- El agente de usuario móvil se aplica a nivel de perfil (Qt 6 no permite un agente de usuario por página). Cambiar entre «Móvil» y «Escritorio» recarga las pestañas abiertas para aplicar el cambio.
- Las pestañas privadas usan un `QWebEngineProfile` sin registro en disco; aun así, el sistema operativo o la red pueden conservar metadatos ajenos al navegador.
- La restauración de sesión guarda hasta 15 pestañas normales con sus URL (no el estado de formularios ni el historial interno de cada pestaña).
- El botón «Abrir» de una descarga completada y «Abrir carpeta» usan las aplicaciones predeterminadas del sistema.
- La primera vez que se abre una página con certificado no válido se pide confirmación; continuar queda a decisión del usuario y se avisa de que no es recomendable introducir datos personales.
- **Límites de la seguridad**: la lista de bloqueo integrada es una selección propia de 44 dominios de anuncios, analítica y rastreadores, no una lista EasyList completa; no oculta los huecos de anuncios ni bloquea contenido servido desde el mismo dominio del sitio. «HTTPS obligatorio» redirige las navegaciones principales `http://` a sitios públicos, pero no reescribe los subrecursos `http://` de una página ni los hosts locales/IP; si un sitio no admite HTTPS la carga falla. Las cabeceras `DNT`/`Sec-GPC` son una petición voluntaria que muchos sitios ignoran. Los permisos se recuerdan por origen (esquema, host y puerto) y tipo de permiso, solo cuando el sitio los pide, y nunca se guardan desde pestañas privadas.
- **Borrado al salir**: la eliminación de `perfil\` y `cache\` se completa al volver a abrir la aplicación, antes de crear el perfil de Chromium. Si el proceso se cierra de forma forzada (sin pasar por el cierre normal de la ventana), el borrado no llega a ejecutarse.
- **Apps**: las apps del catálogo son enlaces a servicios de terceros (no se integran con ellos ni guardan credenciales); las apps personalizadas solo necesitan nombre y URL. Las apps del catálogo no se pueden borrar, solo desfijar; las personalizadas sí se eliminan con confirmación.
