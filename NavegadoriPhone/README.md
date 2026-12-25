# Navegador Móvil para iPhone — 1.2.0

Versión nativa para iPhone del navegador **Navegador Móvil**, escrita en **Swift** con **UIKit** y **WKWebView**. Es un proyecto de **Xcode** listo para abrir, firmar con tu cuenta de Apple y ejecutar en un iPhone o en el simulador. La **1.2.0** añade el apartado **Comentarios y sugerencias** con el contacto privado por correo y alinea la versión con la app de PC.

> **Aviso importante:** esta carpeta se preparó en un PC con Windows, donde no existe Xcode ni el compilador de Swift para iOS. Por tanto, **no se ha podido compilar, firmar ni probar en un iPhone o simulador** desde ese equipo, y **no se incluye ningún archivo `.ipa`**. La compilación para el simulador sí se ha verificado en la nube con GitHub Actions (`xcodebuild`, sin firma) el 25/12/2026; la compilación y firma para un iPhone real deben hacerse en un Mac con Xcode siguiendo las instrucciones de abajo.

![Icono de Navegador Móvil para iPhone](docs/icono_ios.png)

## Qué incluye

- **Navegador con pestañas** ilimitadas y página de inicio integrada (buscador, «Mis apps», más visitados y recientes).
- **Pestañas privadas** con almacén de datos no persistente: no guardan historial y sus cookies, caché y datos locales se borran al cerrar la última pestaña privada.
- **Barra de direcciones inteligente**: busca con el motor elegido o interpreta direcciones, dominios sin protocolo, `localhost`, IPv4/IPv6 y rutas locales. Las URLs externas (`mailto:`, `tel:`, `whatsapp:`, etc.) se abren en su app correspondiente.
- **Catálogo de 37 apps en 9 categorías**, con 8 apps fijadas por defecto en «Mis apps», buscador de apps, apps personalizadas y eliminación de las propias. Los datos coinciden con la versión de PC.
- **Historial** (máximo 300 entradas), **marcadores**, **descargas** y **ajustes**.
- **Seguridad funcional** (ver más abajo): bloqueo de rastreadores con listas de contenido de WebKit, HTTPS obligatorio, señales DNT/GPC, lista personalizada de dominios bloqueados y borrado de datos al salir.
- **Diseño en español**, con tema Sistema/Claro/Oscuro y soporte de modo oscuro en las páginas integradas.
- **Descargas** guardadas en la carpeta `Descargas` de la app, visibles desde la app **Archivos** de iOS.
- **Permisos de web**: diálogos nativos para alertas, confirmaciones, campos de texto, cámara/micrófono y ubicación.
- **Comentarios y sugerencias (1.2.0)**: panel con la tarjeta «Escríbeme al privado» (correo `am4437612@gmail.com`, botones «Escribir correo» y «Copiar correo»), formulario de comentario (tipo, texto de hasta 2000 caracteres y contacto opcional) y lista de comentarios guardados. «Enviar por correo» abre la app de Correo con destinatario, asunto y cuerpo ya escritos; si no se puede abrir, copia el mensaje al portapapeles. Se abre desde el menú ⋮ → «Comentarios y sugerencias», desde Ajustes → «Acerca de» y desde el enlace «¿Sugerencias? Escríbeme al privado» de la página de inicio. Los comentarios se guardan solo en el dispositivo (`comentarios.json`) hasta que tú los envías.

## Requisitos

- Un **Mac** con **Xcode 15 o posterior** (el proyecto se preparó para Xcode 15: declara `LastUpgradeCheck = 1500` y no se ha abierto en versiones posteriores).
- **iOS 15.0 o posterior** en el iPhone (el proyecto usa APIs de iOS 15 como `WKDownloadDelegate`, `UISheetPresentationController` y el permiso de captura de medios).
- Una **cuenta de Apple** para firmar:
  - **Apple ID gratuito (equipo personal):** instala en tu propio iPhone, pero la firma caduca a los **7 días** y hay que volver a instalar; requiere activar el **Modo de desarrollador** en iOS 16 o posterior.
  - **Apple Developer Program (de pago):** necesario para distribución por TestFlight, App Store o instalación prolongada en varios dispositivos.

## Abrir y ejecutar en un iPhone o simulador

1. Copia la carpeta `NavegadoriPhone` completa al Mac.
2. Abre el proyecto:
   ```bash
   open NavegadoriPhone.xcodeproj
   ```
   También puedes abrir `NavegadorMovil.xcodeproj` desde el Finder con doble clic.
3. En Xcode, selecciona el proyecto **NavegadorMovil** en el navegador de proyectos y elige el destino **NavegadorMovil**.
4. Ve a **Signing & Capabilities** y marca **Automatically manage signing**.
5. Elige tu **Team**. Si Xcode avisa de que el identificador no está disponible, cambia `PRODUCT_BUNDLE_IDENTIFIER` por uno único tuyo (por ejemplo `com.tunombre.navegadormovil`) en la pestaña **General** o en **Build Settings**.
6. Conecta el iPhone por cable, desbloquéalo y confía en este Mac. En iOS 16 o posterior activa **Ajustes › Privacidad y seguridad › Modo de desarrollador** y reinicia el teléfono si lo pide.
7. Elige tu iPhone en la barra de destinos y pulsa **Run** (⌘R). En un equipo personal puede que tengas que confiar en el desarrollador en **Ajustes › General › VPN y gestión de dispositivos** la primera vez.

### Crear un `.ipa` (requiere Mac y firma)

El `.ipa` **no** se puede generar en Windows ni con un Apple ID gratuito para instalar en otros teléfonos. En un Mac:

1. Elige el destino **Any iOS Device (arm64)**.
2. Menú **Product › Archive**.
3. En el Organizador (**Window › Organizer**), selecciona el archivo y pulsa **Distribute App**.
4. Elige el método adecuado a tu cuenta:
   - **App Store Connect** (TestFlight / App Store), con cuenta de pago.
   - **Ad Hoc** o **Development** para instalar en dispositivos registrados.
   - **Enterprise** solo con cuenta Enterprise.
5. Xcode exportará una carpeta con el `.ipa` firmado (o lo subirá a App Store Connect).

Desde la terminal, el flujo equivalente es `xcodebuild archive` y después `xcodebuild -exportArchive` con un `ExportOptions.plist` que incluya tu `teamID` y el método de distribución.

## Seguridad en la versión iPhone

La versión de PC intercepta las peticiones dentro del proceso; en iOS todo el motor es **WebKit** (`WKWebView`), por lo que se usan sus mecanismos nativos:

| Protección | Cómo funciona en iPhone | Equivalencia con PC |
| --- | --- | --- |
| Rastreadores y anuncios | `WKContentRuleList` con **44 dominios** integrados (los mismos que PC) y reglas `block` para cada dominio y sus subdominios. | Misma lista de rastreadores. |
| Lista personalizada | Los dominios añadidos en **Seguridad y permisos** se normalizan y se unen a la regla de WebKit. | Misma normalización y bloqueo de dominio/subdominios. |
| HTTPS obligatorio | Las navegaciones principales `http://` a dominios públicos se reescriben a `https://` antes de cargar (también los enlaces pulsados y las pestañas abiertas). Excluye `localhost`, `*.localhost`, `*.local`, `*.internal` e IPs. | Misma regla de exclusión local/IP; en PC se aplica en el interceptor. |
| Do Not Track y GPC | Un `WKUserScript` inyectado al inicio del documento define `navigator.doNotTrack = "1"` y `navigator.globalPrivacyControl = true` cuando la opción está activa. | **Limitación:** `WKWebView` no permite añadir cabeceras HTTP globales como `DNT`/`Sec-GPC` en todas las peticiones; las webs que solo lean la cabecera no verán la señal. |
| Borrar al salir | Al pasar la app a segundo plano se borran cookies, caché y datos locales, se marca un aviso persistente y se vuelve a limpiar en el siguiente arranque. | Mismo comportamiento de borrado y marca de inicio (en iOS se aplica al entrar en segundo plano, no solo al matar la app). |
| Borrado manual | **Ajustes › Borrar caché y cookies** vacía el almacén persistente y el privado, limpia `URLCache` y recarga las webs abiertas. | Equivalente a la limpieza de datos de PC. |

Detalles a tener en cuenta:

- Las reglas de WebKit se compilan de forma asíncrona; el JSON se genera con claves ordenadas para no recompilar si los ajustes no cambian. Si la compilación fallara, se reintenta en la siguiente aplicación de ajustes.
- Las señales DNT/GPC son propiedades JavaScript; al cambiarlas se recargan las pestañas web abiertas para que el cambio surta efecto.
- El bloqueo de contenido no actúa sobre peticiones ya realizadas antes de instalar las reglas (por ejemplo, en el primer instante tras abrir la app).
- En modo privado se comparte un almacén no persistente entre las pestañas privadas y se purga por completo al cerrar la última.

## Paridad de datos con la versión de PC (1.2.0)

- **37 apps** en el mismo orden, con las mismas URL, categorías, colores y glifos, y las mismas **8 apps fijadas** por defecto: Google, Instagram, X, WhatsApp, YouTube, Mercado Libre, Gmail y Wikipedia.
- **9 categorías** en el mismo orden y categoría personalizada «Personalizada».
- **6 motores de búsqueda** en el mismo orden y con las mismas plantillas: Google, DuckDuckGo, Bing, Brave, Startpage y Ecosia.
- **44 dominios rastreadores** idénticos.
- **Ajustes por defecto equivalentes:** Google, página de inicio integrada, tema Sistema, sitios de escritorio desactivados, bloqueo de rastreadores activado, HTTPS obligatorio activado, DNT/GPC activado y borrar al salir desactivado; la lista personalizada empieza vacía.
- **15 esquemas externos** idénticos.
- Como en PC, los dominios de la lista personalizada se normalizan sin `www.` ni esquema y solo se aceptan si son válidos.

## Diferencias y limitaciones respecto a PC

- **Motor:** WKWebView (WebKit) en lugar de Qt WebEngine/Chromium. El comportamiento de algunas webs, códecs de vídeo o extensiones puede variar.
- **Sin cabeceras HTTP globales DNT/GPC** (ver tabla). En PC se envían como cabeceras; en iPhone solo como señales JavaScript.
- **Sin restauración de pestañas** entre ejecuciones: al abrir la app se muestra una pestaña nueva. Historial, marcadores, apps, ajustes y datos de sesión sí persisten.
- **Comentarios:** se guardan en `Application Support/NavegadorMovil/comentarios.json` (aparte de `estado.json`), no se borran con «Borrar caché y cookies» ni con «Borrar datos al salir», y no se envían a ningún servidor: solo salen cuando la app abre tu correo.
- **Descargas:** no hay barra de descargas en curso ni reanudación; los archivos terminados aparecen en **Descargas** dentro del menú y en la app Archivos.
- **Permisos por sitio:** no se recuerda la decisión por dominio como en PC; se pregunta de nuevo cuando la web lo solicita.
- **Solo iPhone** (`TARGETED_DEVICE_FAMILY = 1`), sin iPad optimizado ni Mac Catalyst.
- **Cuenta de desarrollador:** el proyecto no incluye `DEVELOPMENT_TEAM` ni certificados; se configuran en Xcode.

## Estructura del proyecto

```
NavegadoriPhone/
├── NavegadorMovil.xcodeproj/          Proyecto Xcode y esquema compartido NavegadorMovil
├── NavegadorMovil/
│   ├── AppDelegate.swift              Ciclo de vida y configuración de escena
│   ├── SceneDelegate.swift            Ventana única y aviso de segundo plano
│   ├── BrowserViewController.swift    Navegador: pestañas, barra, privacidad y datos
│   ├── BrowserDelegate.swift          Navegación, descargas, JS, permisos y ventanas
│   ├── BrowserTab.swift               Modelo de pestaña
│   ├── Catalog.swift                  Apps, buscadores y ajustes
│   ├── Security.swift                 Dominios, HTTPS, normalización y reglas WebKit
│   ├── Store.swift                    Persistencia en Application Support y UserDefaults (estado y comentarios)
│   ├── UrlUtils.swift                 Interpretación de direcciones y página de inicio
│   ├── Pages.swift                    HTML de inicio y errores
│   ├── Panels.swift                   Paneles de pestañas, historial, marcadores, descargas y Comentarios
│   ├── AppsViewController.swift       Catálogo de apps completo
│   ├── SecurityViewController.swift   Seguridad y permisos
│   ├── SettingsViewController.swift   Ajustes
│   ├── Info.plist                     Configuración de la app (nombre, escena, ATS, permisos)
│   └── Assets.xcassets/               Icono 1024×1024 y color de acento
├── docs/icono_ios.png                 Vista previa del icono
├── verificar_proyecto.py              Verificación estática del proyecto
└── README.md
```

## Verificación estática

`verificar_proyecto.py` no compila la app; sirve para detectar errores sencillos antes de abrir Xcode. Comprueba:

- sintaxis Swift de los 14 archivos (si están instalados `tree_sitter` y `tree_sitter_swift`);
- paridad de catálogo, buscadores, ajustes por defecto, esquemas y rastreadores con `NavegadorMovil/browser/config.py` y `security.py`;
- `Info.plist`, icono PNG 1024×1024 opaco, `Contents.json` y esquema de escenas;
- `project.pbxproj` (con `openstep-parser` si está instalado), esquema compartido, fases de fuentes y recursos y ausencia de `Info.plist` en Resources;
- textos de versión, README y ausencia de carpetas de compilación;
- paridad de **Comentarios y sugerencias** con PC: correo `am4437612@gmail.com`, 5 tipos, límite de 2000 caracteres, almacenamiento local en `comentarios.json`, apertura de correo (`mailto:`), portapapeles y puntos de acceso (menú ⋮, Ajustes → Acerca de y página de inicio).

Uso desde la raíz del repositorio (la carpeta que contiene `NavegadorMovil/` y `NavegadoriPhone/`):

```bash
python3 NavegadoriPhone/verificar_proyecto.py
```

Resultado esperado en un entorno con todas las dependencias opcionales: **sin fallos**. Las dependencias opcionales son `tree_sitter`, `tree_sitter_swift` y `openstep-parser`; sin ellas se omiten sus comprobaciones con un aviso.

## Qué falta por comprobar en un Mac

- **La compilación para el simulador ya está verificada** en GitHub Actions (`xcodebuild -sdk iphonesimulator`, sin firma) el 25/12/2026; también pasan las 90 comprobaciones estáticas con analizadores. En un Mac conviene repetirla con tu versión de Xcode para ver posibles avisos.
- Ejecución en iPhone y simulador: navegación, pestañas privadas, descargas, permisos, compilación real de las reglas WebKit, persistencia y el panel Comentarios.
- Firma con tu cuenta de Apple, instalación en dispositivo y, si procede, exportación del `.ipa`.

Estas comprobaciones **no se han podido realizar en este entorno Windows**; cualquier informe de error de Xcode para dispositivo debería resolverse en el Mac antes de distribuir la app.
