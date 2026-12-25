#!/usr/bin/env python3
"""Verificación estática del sitio web de Navegador Móvil.

No sustituye a las pruebas en navegador (ver README), pero comprueba que:
- los datos de apps, buscadores y rastreadores coinciden con la app de PC;
- los enlaces y recursos locales existen y no hay dependencias externas;
- el manifiesto, los iconos, el service worker y las descargas son válidos;
- las versiones mostradas coinciden con los paquetes reales.

Uso: python SitioWeb/verificar_sitio.py
"""
from __future__ import annotations

import ast
import hashlib
import json
import plistlib
import re
import struct
import sys
import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
REPO = RAIZ.parent
CONFIG_PC = REPO / "NavegadorMovil" / "browser" / "config.py"
SEGURIDAD_PC = REPO / "NavegadorMovil" / "browser" / "security.py"
INFO_IPHONE = REPO / "NavegadoriPhone" / "NavegadorMovil" / "Info.plist"
DATOS_JS = RAIZ / "js" / "datos.js"
ENLACE_PC = "https://github.com/am4437612-ctrl/navegador-movil/releases/download/v1.2.0/NavegadorMovil-PC-1.2.0.zip"
GITHUB_REPO = "https://github.com/am4437612-ctrl/navegador-movil"
HASH_PC = "4ddb21a84ecc8344112362d814a337587d8e7b9b8f5ce1c85e38409526ce4a5e"


class Comprobador:
    def __init__(self) -> None:
        self.ok = 0
        self.fallos: list[str] = []

    def check(self, condicion: bool, mensaje: str) -> None:
        if condicion:
            self.ok += 1
            print(f"  OK    {mensaje}")
        else:
            self.fallos.append(mensaje)
            print(f"  FALLO {mensaje}")

    def seccion(self, titulo: str) -> None:
        print(f"\n[{titulo}]")


def _literal(nodo: ast.AST, entorno: dict):
    if isinstance(nodo, ast.Constant):
        return nodo.value
    if isinstance(nodo, ast.Name) and nodo.id in entorno:
        return entorno[nodo.id]
    if isinstance(nodo, ast.Dict):
        if any(k is None for k in nodo.keys):
            raise ValueError("desempaquetado")
        return {_literal(k, entorno): _literal(v, entorno) for k, v in zip(nodo.keys, nodo.values)}
    if isinstance(nodo, (ast.List, ast.Tuple)):
        return [_literal(v, entorno) for v in nodo.elts]
    if isinstance(nodo, ast.Set):
        return list({_literal(v, entorno) for v in nodo.elts})
    if isinstance(nodo, ast.UnaryOp) and isinstance(nodo.op, (ast.USub, ast.UAdd)):
        valor = _literal(nodo.operand, entorno)
        return -valor if isinstance(nodo.op, ast.USub) else valor
    raise ValueError(type(nodo).__name__)


def constantes(path: Path) -> dict:
    arbol = ast.parse(path.read_text(encoding="utf-8"))
    valores: dict = {}
    for nodo in arbol.body:
        objetivo = valor = None
        if isinstance(nodo, ast.Assign) and len(nodo.targets) == 1 and isinstance(nodo.targets[0], ast.Name):
            objetivo, valor = nodo.targets[0].id, nodo.value
        elif isinstance(nodo, ast.AnnAssign) and isinstance(nodo.target, ast.Name) and nodo.value is not None:
            objetivo, valor = nodo.target.id, nodo.value
        if objetivo is not None and valor is not None:
            try:
                valores[objetivo] = _literal(valor, valores)
            except (ValueError, KeyError, TypeError):
                pass
    return valores


def dimensiones_png(path: Path) -> tuple[int, int] | None:
    if not path.exists():
        return None
    datos = path.read_bytes()[:24]
    if len(datos) < 24 or datos[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    return struct.unpack(">II", datos[16:24])


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for bloque in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(bloque)
    return h.hexdigest()


def main() -> int:
    print("Verificación estática de SitioWeb (Navegador Móvil)")
    c = Comprobador()
    faltan = [str(p) for p in (CONFIG_PC, SEGURIDAD_PC, INFO_IPHONE) if not p.exists()]
    if faltan:
        print("Faltan archivos de la app para comparar:\n  " + "\n  ".join(faltan))
        return 2

    pc = constantes(CONFIG_PC)
    seg = constantes(SEGURIDAD_PC)
    info = plistlib.loads(INFO_IPHONE.read_bytes())
    version_pc = str(pc["VERSION"])
    version_ios = str(info["CFBundleShortVersionString"])

    # ------------------------------------------------------------------ #
    c.seccion("Archivos y datos")
    esperados = [
        "index.html", "privacidad.html", "404.html", "css/estilos.css", "js/datos.js", "js/app.js",
        "manifest.webmanifest", "sw.js", "robots.txt", "sitemap.xml", "assets/logo.svg", "assets/icono-192.png",
        "assets/icono-512.png", "assets/apple-touch-icon.png", "assets/og.png", "README.md",
        "verificar_sitio.py", "herramientas/generar_datos.py", "herramientas/generar_iconos.py",
        f"descargas/NavegadorMovil-iPhone-{version_ios}-fuente.zip",
        "descargas/SHA256SUMS.txt",
    ]
    faltan_sitio = [rel for rel in esperados if not (RAIZ / rel).is_file()]
    c.check(not faltan_sitio, "Todos los archivos del sitio existen" + (f" (faltan: {faltan_sitio})" if faltan_sitio else ""))

    texto_datos = DATOS_JS.read_text(encoding="utf-8")
    m = re.search(r"window\.NAVEGADOR_DATOS\s*=\s*(\{.*\})\s*;\s*$", texto_datos, re.S)
    datos = json.loads(m.group(1)) if m else {}
    c.check(bool(datos), "js/datos.js contiene JSON válido en window.NAVEGADOR_DATOS")
    c.check(datos.get("versionPc") == version_pc, f"Versión de PC en el sitio: {version_pc}")
    c.check(datos.get("versionIphone") == version_ios, f"Versión de iPhone en el sitio: {version_ios}")

    apps_pc = [
        {"name": str(a["name"]), "url": str(a["url"]), "category": str(a["category"]),
         "color": str(a["color"]), "glyph": str(a["glyph"]), "default": bool(a["default"])}
        for a in pc["APP_CATALOG"]
    ]
    c.check(datos.get("apps") == apps_pc, f"Catálogo de {len(apps_pc)} apps idéntico a la app de PC")
    c.check(datos.get("categories") == list(pc["APP_CATEGORIES"]), "9 categorías idénticas a la app de PC")
    motores_pc = [
        {"id": clave, "name": str(datos_m["name"]), "template": str(datos_m["url"])}
        for clave, datos_m in pc["SEARCH_ENGINES"].items()
    ]
    c.check(datos.get("searchEngines") == motores_pc, "6 buscadores idénticos a la app de PC")
    c.check(datos.get("defaultSearchEngine") == pc["DEFAULT_SEARCH_ENGINE"], "Buscador por defecto idéntico")
    c.check(datos.get("trackerDomains") == list(seg["TRACKER_DOMAINS"]),
            f"{len(seg['TRACKER_DOMAINS'])} dominios de rastreo idénticos a la app de PC")
    c.check(sum(1 for a in apps_pc if a["default"]) == 8, "8 apps fijadas por defecto")

    # ------------------------------------------------------------------ #
    c.seccion("HTML, CSS y accesibilidad")
    index = (RAIZ / "index.html").read_text(encoding="utf-8")
    privacidad = (RAIZ / "privacidad.html").read_text(encoding="utf-8")
    pagina404 = (RAIZ / "404.html").read_text(encoding="utf-8")
    for nombre, html in (("index.html", index), ("privacidad.html", privacidad), ("404.html", pagina404)):
        c.check('lang="es"' in html and 'charset="utf-8"' in html and 'name="viewport"' in html,
                f"{nombre}: idioma español, UTF-8 y viewport")
        c.check(bool(re.search(r"<title>[^<]+</title>", html)), f"{nombre}: tiene título")
        c.check('http-equiv="refresh"' not in html.lower(), f"{nombre}: sin redirecciones ocultas")
    c.check(index.count("<h1") == 1, "index.html tiene un único H1")
    c.check('name="description"' in index, "index.html tiene meta descripción")
    c.check('property="og:image"' in index and "https://navegador-movil.beacon.host/assets/og.png" in index
            and (RAIZ / "assets" / "og.png").exists(), "Metadatos Open Graph con imagen absoluta")
    c.check('<link rel="canonical" href="https://navegador-movil.beacon.host/">' in index
            and 'property="og:url" content="https://navegador-movil.beacon.host/"' in index,
            "URL canónica y og:url de la web pública")
    c.check('<link rel="canonical" href="https://navegador-movil.beacon.host/privacidad.html">' in privacidad,
            "privacidad.html tiene URL canónica")
    ids = ["inicio", "buscador", "consulta", "motor", "caracteristicas", "apps", "apps-buscar", "apps-categorias",
           "mis-apps-rejilla", "apps-rejilla", "seguridad", "form-comprobar", "dominio", "resultado",
           "bloqueos-lista", "descargar", "ayuda", "boton-tema", "boton-menu"]
    faltan_ids = [i for i in ids if f'id="{i}"' not in index]
    c.check(not faltan_ids, "IDs clave de index.html presentes" + (f" (faltan: {faltan_ids})" if faltan_ids else ""))
    imagenes_sin_alt = re.findall(r"<img\b(?![^>]*\balt=)[^>]*>", index + privacidad + pagina404)
    c.check(not imagenes_sin_alt, "Todas las imágenes tienen atributo alt")
    c.check('class="saltar"' in index and 'id="contenido"' in privacidad, "Enlaces para saltar al contenido")

    # Recursos externos en HTML (el formulario de búsqueda puede usar action externo como respaldo sin JS).
    html_total = index + privacidad + pagina404
    externos = re.findall(r'<(?:script|img|source|iframe)\b[^>]*\bsrc\s*=\s*["\'](?:https?:)?//', html_total, re.I)
    for etiqueta in re.findall(r"<link\b[^>]*>", html_total, re.I):
        if 'rel="canonical"' not in etiqueta and re.search(r'href\s*=\s*["\'](?:https?:)?//', etiqueta, re.I):
            externos.append(etiqueta)
    c.check(not externos, "Sin scripts, estilos, fuentes o imágenes externas en el HTML")
    c.check('integrity=' not in index and "googleapis" not in index and "cdn." not in index.lower(),
            "Sin CDN ni dependencias de terceros en index.html")
    css = (RAIZ / "css" / "estilos.css").read_text(encoding="utf-8")
    c.check("@import" not in css and "url(http" not in css and "url('http" not in css,
            "CSS sin @import ni recursos remotos")
    c.check("[hidden]" in css and "display: none !important" in css, "Regla [hidden] para elementos ocultos")
    c.check("prefers-reduced-motion" in css and "prefers-color-scheme" in index,
            "Soporte de movimiento reducido y preferencia de tema del sistema")

    # SEO para Google: datos estructurados, sitemap y robots.
    ld_bloques = re.findall(r'<script type="application/ld\+json">(.*?)</script>', index, re.S)
    ld = json.loads(ld_bloques[0]) if len(ld_bloques) == 1 else {}
    nodos = {n.get("@type"): n for n in ld.get("@graph", []) if isinstance(n, dict)}
    app_ld = nodos.get("SoftwareApplication", {})
    c.check(set(nodos) >= {"WebSite", "SoftwareApplication", "FAQPage"},
            "Datos estructurados JSON-LD válidos: WebSite, SoftwareApplication y FAQPage")
    c.check(str(app_ld.get("softwareVersion")) == version_pc and app_ld.get("operatingSystem", "").startswith("Windows")
            and app_ld.get("applicationCategory") == "BrowserApplication"
            and app_ld.get("offers", {}).get("price") == "0"
            and app_ld.get("downloadUrl") == ENLACE_PC
            and app_ld.get("codeRepository") == GITHUB_REPO,
            "SoftwareApplication refleja versión, sistemas, licencia gratuita, descarga de PC y código en GitHub")
    c.check(len(nodos.get("FAQPage", {}).get("mainEntity", [])) >= 4
            and all("acceptedAnswer" in q for q in nodos.get("FAQPage", {}).get("mainEntity", [])),
            "FAQPage con respuestas para las preguntas visibles")
    try:
        import xml.etree.ElementTree as ET
        sitemap = ET.parse(RAIZ / "sitemap.xml").getroot()
        locs = [e.text for e in sitemap.iter() if e.tag.endswith("loc")]
        sitemap_ok = locs == ["https://navegador-movil.beacon.host/", "https://navegador-movil.beacon.host/privacidad.html"]
    except (ET.ParseError, OSError):
        locs, sitemap_ok = [], False
    c.check(sitemap_ok, "sitemap.xml válido con la portada y la página de privacidad")
    robots = (RAIZ / "robots.txt").read_text(encoding="utf-8")
    c.check("Allow: /" in robots and "Sitemap: https://navegador-movil.beacon.host/sitemap.xml" in robots,
            "robots.txt permite el rastreo y declara el sitemap")

    # Enlaces locales del HTML.
    base = RAIZ
    enlaces_roto = []
    for html_nombre, html in (("index.html", index), ("privacidad.html", privacidad), ("404.html", pagina404)):
        for attr, destino in re.findall(r'\b(href|src)\s*=\s*["\']([^"\']+)["\']', html):
            if destino.startswith(("#", "http://", "https://", "mailto:", "tel:", "data:", "javascript:")):
                continue
            ruta = destino.split("#", 1)[0].split("?", 1)[0]
            if not ruta:
                continue
            if not (base / ruta).exists():
                enlaces_roto.append(f"{html_nombre}: {destino}")
    c.check(not enlaces_roto, "Enlaces y recursos locales existen" + (f" ({enlaces_roto[:4]})" if enlaces_roto else ""))
    c.check(ENLACE_PC in index and 'target="_blank"' in index
            and "Descargar para Windows" in index,
            "Botón de descarga de PC apunta al paquete público de GitHub Releases")
    c.check(f'href="descargas/NavegadorMovil-iPhone-{version_ios}-fuente.zip"' in index, "Botón de descarga de iPhone apunta al ZIP actual")
    c.check(f'id="version-pc">{version_pc}<' in index and f'id="version-iphone">{version_ios}<' in index,
            "Versiones visibles en las tarjetas de descarga coinciden")

    # ------------------------------------------------------------------ #
    c.seccion("JavaScript, manifiesto y service worker")
    app_js = (RAIZ / "js" / "app.js").read_text(encoding="utf-8")
    piezas = ["NAVEGADOR_DATOS", "nm-fijadas", "nm-bloqueos", "nm-tema", "nm-motor", "serviceWorker",
              "pareceDireccion", "extraerHost", "pintarApps", "mostrarComprobacion"]
    c.check(all(p in app_js for p in piezas), "app.js incluye buscador, apps, comprobador, tema y service worker")
    c.check("eval(" not in app_js and "document.write" not in app_js and "innerHTML = '<" not in app_js,
            "app.js sin eval, document.write ni HTML inseguro evidente")
    c.check(app_js.count("addEventListener") >= 10, "app.js registra eventos de interfaz")

    manifiesto = json.loads((RAIZ / "manifest.webmanifest").read_text(encoding="utf-8"))
    c.check(manifiesto.get("name") == "Navegador Móvil" and manifiesto.get("display") == "standalone"
            and manifiesto.get("lang") == "es" and manifiesto.get("start_url") == "./index.html",
            "manifest.webmanifest válido, en español y modo aplicación")
    iconos_ok = True
    for icono in manifiesto.get("icons", []):
        ruta = RAIZ / icono.get("src", "")
        ancho_alto = [int(x) for x in str(icono.get("sizes", "0x0")).split("x")]
        if dimensiones_png(ruta) != tuple(ancho_alto):
            iconos_ok = False
    c.check(iconos_ok and len(manifiesto.get("icons", [])) >= 2, "Iconos del manifiesto existen y miden lo declarado")

    sw = (RAIZ / "sw.js").read_text(encoding="utf-8")
    c.check("caches.open" in sw and "install" in sw and "activate" in sw and "fetch" in sw,
            "Service worker con caché, instalación, activación y fetch")
    c.check("'/descargas/'" in sw or "/descargas/" in sw, "Service worker no interviene las descargas grandes")
    rutas_cache = re.findall(r"'(\./[^']*)'", sw)
    c.check(bool(rutas_cache) and all((RAIZ / r[2:]).exists() or r == "./" for r in rutas_cache),
            "Todos los recursos precargados por el service worker existen")
    c.check((RAIZ / "robots.txt").read_text(encoding="utf-8").strip().startswith("User-agent:"), "robots.txt presente")

    # ------------------------------------------------------------------ #
    c.seccion("Iconos, descargas y sumas SHA-256")
    for nombre, medida in (("icono-192.png", (192, 192)), ("icono-512.png", (512, 512)),
                           ("apple-touch-icon.png", (180, 180)), ("og.png", (1200, 630))):
        c.check(dimensiones_png(RAIZ / "assets" / nombre) == medida, f"assets/{nombre}: {medida[0]}×{medida[1]}")

    descargas = RAIZ / "descargas"
    ios_zip = descargas / f"NavegadorMovil-iPhone-{version_ios}-fuente.zip"
    ruta = ios_zip
    valido = False
    if ruta.exists():
        try:
            with zipfile.ZipFile(ruta) as zf:
                valido = zf.testzip() is None and any(n.endswith("project.pbxproj") for n in zf.namelist())
        except zipfile.BadZipFile:
            valido = False
    c.check(valido and ruta.exists() and ruta.stat().st_size > 100_000,
            f"{ruta.name}: ZIP íntegro y con project.pbxproj")
    c.check(ENLACE_PC.startswith("https://github.com/") and "/releases/download/" in ENLACE_PC,
            "El paquete de PC tiene enlace público en GitHub Releases")
    sumas = (descargas / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines()
    esperadas = {linea.split("  ", 1)[1]: linea.split("  ", 1)[0] for linea in sumas if "  " in linea}
    ok_ios = (ios_zip.exists() and esperadas.get(ios_zip.name) == sha256(ios_zip))
    ok_pc = esperadas.get(f"NavegadorMovil-PC-{version_pc}.zip") == HASH_PC
    c.check(ok_ios and ok_pc and len(esperadas) == 2,
            "SHA256SUMS.txt: hash del ZIP de iPhone verificado y hash del paquete de PC documentado")

    # ------------------------------------------------------------------ #
    c.seccion("Documentación")
    readme = (RAIZ / "README.md").read_text(encoding="utf-8") if (RAIZ / "README.md").exists() else ""
    c.check(bool(readme) and version_pc in readme and version_ios in readme, "README del sitio con versiones actuales")
    c.check("python -m http.server" in readme and "publicar" in readme.lower(), "README explica vista local y publicación")
    c.check("GTK" not in readme and len(readme) > 800, "README con contenido suficiente")

    print("\n" + "=" * 62)
    print(f"Comprobaciones superadas: {c.ok}")
    if c.fallos:
        print(f"Fallos: {len(c.fallos)}")
        for fallo in c.fallos:
            print("  - " + fallo)
        return 1
    print("Resultado: TODO OK (verificación estática; probar también en navegador)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
