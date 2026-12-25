#!/usr/bin/env python3
"""Verificación estática del proyecto iPhone «Navegador Móvil».

No compila ni firma la app (eso requiere macOS y Xcode). Revisa:
- sintaxis Swift (si están instalados tree_sitter y tree_sitter_swift);
- paridad del catálogo, buscadores, ajustes y rastreadores con la versión de PC;
- Info.plist, Assets.xcassets y el icono 1024×1024;
- estructura de project.pbxproj, esquema compartido y carpeta del proyecto;
- textos de versión y README.

Uso: python3 verificar_proyecto.py
"""
from __future__ import annotations

import ast
import json
import plistlib
import re
import struct
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
REPO = RAIZ.parent
APP = RAIZ / "NavegadorMovil"
PBX = RAIZ / "NavegadorMovil.xcodeproj" / "project.pbxproj"
ESQUEMA = RAIZ / "NavegadorMovil.xcodeproj" / "xcshareddata" / "xcschemes" / "NavegadorMovil.xcscheme"
WORKSPACE = RAIZ / "NavegadorMovil.xcodeproj" / "project.xcworkspace" / "contents.xcworkspacedata"
CONFIG_PC = REPO / "NavegadorMovil" / "browser" / "config.py"
SEGURIDAD_PC = REPO / "NavegadorMovil" / "browser" / "security.py"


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


def _resolver_literal(nodo: ast.AST, entorno: dict):
    """Evalúa un literal permitiendo referencias a constantes ya leídas."""
    if isinstance(nodo, ast.Name):
        if nodo.id in entorno:
            return entorno[nodo.id]
        raise ValueError(nodo.id)
    if isinstance(nodo, ast.Constant):
        return nodo.value
    if isinstance(nodo, ast.Dict):
        if any(clave is None for clave in nodo.keys):
            raise ValueError("desempaquetado")
        return {_resolver_literal(k, entorno): _resolver_literal(v, entorno)
                for k, v in zip(nodo.keys, nodo.values)}
    if isinstance(nodo, ast.List):
        return [_resolver_literal(v, entorno) for v in nodo.elts]
    if isinstance(nodo, ast.Tuple):
        return tuple(_resolver_literal(v, entorno) for v in nodo.elts)
    if isinstance(nodo, ast.Set):
        return {_resolver_literal(v, entorno) for v in nodo.elts}
    if isinstance(nodo, ast.UnaryOp) and isinstance(nodo.op, (ast.USub, ast.UAdd)):
        valor = _resolver_literal(nodo.operand, entorno)
        return -valor if isinstance(nodo.op, ast.USub) else +valor
    raise ValueError(type(nodo).__name__)


def cargar_asignaciones_python(path: Path) -> dict:
    """Lee constantes de un módulo Python sin importarlo (evita depender de PySide6)."""
    arbol = ast.parse(path.read_text(encoding="utf-8"))
    valores: dict = {}
    for nodo in arbol.body:
        nombre = None
        valor = None
        if isinstance(nodo, ast.Assign) and len(nodo.targets) == 1 and isinstance(nodo.targets[0], ast.Name):
            nombre = nodo.targets[0].id
            valor = nodo.value
        elif isinstance(nodo, ast.AnnAssign) and isinstance(nodo.target, ast.Name) and nodo.value is not None:
            nombre = nodo.target.id
            valor = nodo.value
        if nombre is not None and valor is not None:
            try:
                valores[nombre] = _resolver_literal(valor, valores)
            except (ValueError, TypeError, KeyError):
                pass
    return valores


def crear_parser_swift():
    try:
        import tree_sitter
        import tree_sitter_swift
    except ImportError:
        return None
    try:
        lenguaje = tree_sitter.Language(tree_sitter_swift.language())
        try:
            return tree_sitter.Parser(lenguaje)
        except TypeError:
            parser = tree_sitter.Parser()
            parser.set_language(lenguaje)
            return parser
    except Exception:
        return None


def comprobar_sintaxis_swift(c: Comprobador) -> None:
    c.seccion("Sintaxis Swift")
    parser = crear_parser_swift()
    archivos = sorted(APP.glob("*.swift"))
    c.check(len(archivos) == 14, f"Hay 14 archivos Swift en NavegadorMovil/ ({len(archivos)})")
    if parser is None:
        print("  AVISO tree_sitter/tree_sitter_swift no disponibles: se omite la revisión sintáctica.")
        return
    for path in archivos:
        fuente = path.read_bytes()
        arbol = parser.parse(fuente)
        problemas = 0
        pila = [arbol.root_node]
        while pila:
            nodo = pila.pop()
            if nodo.type == "ERROR" or nodo.is_missing:
                problemas += 1
            pila.extend(nodo.children)
        c.check(problemas == 0, f"{path.name}: sin errores de sintaxis Swift")


def comprobar_paridad(c: Comprobador, pc_config: dict, pc_seguridad: dict, catalog_swift: str, security_swift: str, urlutils_swift: str) -> None:
    c.seccion("Paridad con la versión de PC")
    version_pc = pc_config.get("VERSION")
    c.check(version_pc == "1.2.0", f"Versión de PC de referencia: {version_pc}")

    m = re.search(r"static let categories\s*=\s*\[(.*?)\]", catalog_swift, re.S)
    cats_swift = re.findall(r'"([^"]+)"', m.group(1)) if m else []
    c.check(cats_swift == list(pc_config["APP_CATEGORIES"]), f"Categorías del catálogo idénticas a PC ({len(cats_swift)})")

    patron = re.compile(
        r'AppEntry\(name: "([^"]*)", url: "([^"]*)", category: "([^"]*)", '
        r'color: "([^"]*)", glyph: "([^"]*)", pinned: (true|false)\)'
    )
    apps_swift = patron.findall(catalog_swift)
    apps_pc = [
        (a["name"], a["url"], a["category"], a["color"], a["glyph"], "true" if a["default"] else "false")
        for a in pc_config["APP_CATALOG"]
    ]
    c.check(len(apps_swift) == len(apps_pc) == 37, f"Catálogo con 37 apps en Swift ({len(apps_swift)}) y PC ({len(apps_pc)})")
    c.check(apps_swift == apps_pc, "Nombre, URL, categoría, color, glifo y fijada por defecto coinciden con PC")
    fijadas_swift = sum(1 for a in apps_swift if a[5] == "true")
    fijadas_pc = sum(1 for a in pc_config["APP_CATALOG"] if a["default"])
    c.check(fijadas_swift == fijadas_pc == 8, f"8 apps fijadas por defecto ({fijadas_swift} en Swift, {fijadas_pc} en PC)")

    # Buscadores
    bloque_nombres = re.search(r"var name: String \{(.*?)\n    \}", catalog_swift, re.S)
    bloque_plantillas = re.search(r"var template: String \{(.*?)\n    \}", catalog_swift, re.S)
    nombres_txt = bloque_nombres.group(1) if bloque_nombres else ""
    plantillas_txt = bloque_plantillas.group(1) if bloque_plantillas else ""
    claves_swift = re.findall(r'case \.([a-z]+): return "', nombres_txt)
    motores_pc = pc_config["SEARCH_ENGINES"]
    c.check(claves_swift == list(motores_pc.keys()), f"Mismos buscadores y en el mismo orden que PC ({len(claves_swift)})")
    for clave, datos in motores_pc.items():
        n = re.search(r'case \.' + re.escape(clave) + r': return "([^"]+)"', nombres_txt)
        t = re.search(r'case \.' + re.escape(clave) + r': return "([^"]+)"', plantillas_txt)
        c.check(bool(n) and n.group(1) == datos["name"] and bool(t) and t.group(1) == datos["url"],
                f"Buscador {datos['name']}: nombre y URL iguales a PC")

    # Ajustes por defecto
    bloque_ajustes = re.search(r"struct BrowserSettings: Codable \{(.*?)\n\}", catalog_swift, re.S)
    ajustes_txt = bloque_ajustes.group(1) if bloque_ajustes else ""
    campos = re.findall(r"var (\w+): (String|Bool|\[String\]) = ([^\n]+)", ajustes_txt)
    swift_defaults: dict = {}
    for nombre, tipo, bruto in campos:
        bruto = bruto.strip()
        if tipo == "String":
            swift_defaults[nombre] = bruto.strip('"')
        elif tipo == "Bool":
            swift_defaults[nombre] = bruto == "true"
        elif tipo == "[String]":
            swift_defaults[nombre] = [] if bruto == "[]" else bruto
    d_pc = pc_config["DEFAULT_SETTINGS"]
    esperado = {
        "searchEngine": d_pc["search_engine"],
        "homepage": d_pc["homepage"],
        "theme": d_pc["theme"],
        "desktopSites": d_pc["desktop_sites"] == "1",
        "blockTrackers": d_pc["block_trackers"] == "1",
        "httpsOnly": d_pc["https_only"] == "1",
        "sendDnt": d_pc["send_dnt"] == "1",
        "clearOnExit": d_pc["clear_on_exit"] == "1",
        "blocklist": [],
    }
    c.check(swift_defaults == esperado, "Ajustes por defecto de BrowserSettings equivalentes a PC")
    c.check(all(f"forKey: .{clave}" in ajustes_txt for clave in esperado), "Todos los ajustes se decodifican con valor por defecto")

    # Rastreadores
    bloque_dominios = re.search(r"static let trackerDomains: \[String\] = \[(.*?)\n    \]", security_swift, re.S)
    dominios_swift = re.findall(r'"([^"]+)"', bloque_dominios.group(1)) if bloque_dominios else []
    dominios_pc = list(pc_seguridad["TRACKER_DOMAINS"])
    c.check(len(dominios_swift) == len(dominios_pc) == 44, f"44 dominios de rastreadores en Swift ({len(dominios_swift)}) y PC ({len(dominios_pc)})")
    c.check(dominios_swift == dominios_pc, "Lista integrada de rastreadores idéntica a PC")

    # Reglas de contenido WebKit: el filtro debe aplicarse a la URL del recurso,
    # con ancla de inicio, sin alternancia «|» y cubriendo dominio y subdominios.
    inicio_reglas = security_swift.find("static func ruleListJSON")
    bloque_reglas = security_swift[inicio_reglas:] if inicio_reglas >= 0 else ""
    c.check(inicio_reglas >= 0, "Security.swift define ruleListJSON")
    c.check(r'let filter = "^https?://([^/]*@)?([^/]+\\.)?" + literal + "[:/]"' in bloque_reglas
            and '"url-filter": filter' in bloque_reglas
            and '"if-domain"' not in bloque_reglas
            and '"|"' not in bloque_reglas,
            "Reglas WebKit con url-filter anclado por dominio (sin if-domain ni alternancia)")
    c.check('options: [.sortedKeys]' in bloque_reglas,
            "JSON de reglas estable (claves ordenadas) para no recompilar sin cambios")

    # Comprueba el patrón previsto (regex de Python; no sustituye la compilación WebKit).
    filtro_prueba = "^https?://([^/]*@)?([^/]+\\.)?" + re.escape("doubleclick.net") + "[:/]"
    bloquea = [
        "https://doubleclick.net/",
        "http://doubleclick.net:8080/x",
        "https://stats.g.doubleclick.net/ad.js",
        "https://usuario:clave@doubleclick.net/x",
    ]
    no_bloquea = [
        "https://notdoubleclick.net/x",
        "https://doubleclick.net.ejemplo.com/x",
        "https://ejemplo.com/?destino=https://doubleclick.net/",
    ]
    c.check(all(re.search(filtro_prueba, url) for url in bloquea)
            and not any(re.search(filtro_prueba, url) for url in no_bloquea),
            "El patrón url-filter cubre dominio, puerto y subdominios sin afectar a dominios parecidos")

    # Esquemas externos
    bloque_esquemas = re.search(r"static let externalSchemes: Set<String> = \[(.*?)\]", urlutils_swift, re.S)
    esquemas_swift = set(re.findall(r'"([^"]+)"', bloque_esquemas.group(1))) if bloque_esquemas else set()
    c.check(esquemas_swift == set(pc_config["EXTERNAL_SCHEMES"]), f"Esquemas externos idénticos a PC ({len(esquemas_swift)})")


def comprobar_info_y_assets(c: Comprobador, pc_config: dict) -> None:
    c.seccion("Info.plist y Assets.xcassets")
    plist = plistlib.loads((APP / "Info.plist").read_bytes())
    c.check(plist.get("CFBundleDisplayName") == "Navegador Móvil", "Nombre visible: Navegador Móvil")
    c.check(plist.get("CFBundleShortVersionString") == "1.2.0", "CFBundleShortVersionString = 1.2.0")
    c.check(plist.get("CFBundleVersion") == "1", "CFBundleVersion = 1")
    c.check(plist.get("CFBundleIconName") == "AppIcon", "CFBundleIconName = AppIcon")
    c.check(plist.get("CFBundleDevelopmentRegion") == "es", "Región de desarrollo: es")
    c.check(plist.get("LSRequiresIPhoneOS") is True, "LSRequiresIPhoneOS = true")

    manifiesto = plist.get("UIApplicationSceneManifest", {})
    configuraciones = manifiesto.get("UISceneConfigurations", {}).get("UIWindowSceneSessionRoleApplication", [])
    escena_ok = any(
        cfg.get("UISceneDelegateClassName") == "$(PRODUCT_MODULE_NAME).SceneDelegate"
        and cfg.get("UISceneConfigurationName") == "Default Configuration"
        for cfg in configuraciones
    )
    c.check(escena_ok and manifiesto.get("UIApplicationSupportsMultipleScenes") is False,
            "Escena única con SceneDelegate declarada en Info.plist")

    ats = plist.get("NSAppTransportSecurity", {})
    c.check(ats.get("NSAllowsArbitraryLoadsInWebContent") is True and ats.get("NSAllowsLocalNetworking") is True,
            "ATS permite contenido web HTTP y red local para el modo sin HTTPS obligatorio")
    claves_privacidad = [
        "NSCameraUsageDescription",
        "NSMicrophoneUsageDescription",
        "NSLocationWhenInUseUsageDescription",
        "NSPhotoLibraryUsageDescription",
    ]
    c.check(all(isinstance(plist.get(k), str) and len(plist[k]) > 20 for k in claves_privacidad),
            "Descripciones de uso de cámara, micrófono, ubicación y fotos en español")
    c.check(plist.get("UIFileSharingEnabled") is True and plist.get("LSSupportsOpeningDocumentsInPlace") is True,
            "Documentos y descargas visibles en la app Archivos")
    orientaciones = plist.get("UISupportedInterfaceOrientations", [])
    c.check(set(orientaciones) == {"UIInterfaceOrientationPortrait", "UIInterfaceOrientationLandscapeLeft", "UIInterfaceOrientationLandscapeRight"},
            "Orientaciones vertical y horizontal (sin boca abajo)")

    raiz_assets = APP / "Assets.xcassets"
    archivos_json = sorted(raiz_assets.rglob("Contents.json"))
    c.check(len(archivos_json) == 3, f"Assets.xcassets con 3 catálogos Contents.json ({len(archivos_json)})")
    datos_json = []
    for path in archivos_json:
        try:
            datos_json.append(json.loads(path.read_text(encoding="utf-8")))
            valido = True
        except (ValueError, OSError):
            valido = False
        c.check(valido, f"{path.relative_to(APP)}: JSON válido")
    icono_json = json.loads((raiz_assets / "AppIcon.appiconset" / "Contents.json").read_text(encoding="utf-8"))
    imagenes = icono_json.get("images", [])
    c.check(len(imagenes) == 1 and imagenes[0].get("filename") == "AppIcon.png"
            and imagenes[0].get("size") == "1024x1024" and imagenes[0].get("platform") == "ios",
            "AppIcon.appiconset declara AppIcon.png de 1024×1024 para iOS")
    icono = raiz_assets / "AppIcon.appiconset" / "AppIcon.png"
    if icono.exists():
        datos = icono.read_bytes()
        ancho, alto = struct.unpack(">II", datos[16:24])
        profundidad, tipo_color = datos[24], datos[25]
        c.check(datos[:8] == b"\x89PNG\r\n\x1a\n" and (ancho, alto) == (1024, 1024)
                and profundidad == 8 and tipo_color in (0, 2),
                f"Icono PNG real de 1024×1024 RGB sin transparencia (tipo {tipo_color})")
    else:
        c.check(False, "Falta AppIcon.png")
    acento = json.loads((raiz_assets / "AccentColor.colorset" / "Contents.json").read_text(encoding="utf-8"))
    colores = acento.get("colors", [])
    c.check(len(colores) == 1 and colores[0].get("color", {}).get("color-space") == "srgb",
            "Color de acento definido en sRGB")
    c.check((RAIZ / "docs" / "icono_ios.png").exists(), "Vista previa del icono en docs/icono_ios.png")


def comprobar_proyecto(c: Comprobador, pc_config: dict) -> None:
    c.seccion("Proyecto Xcode")
    swift_files = sorted(p.name for p in APP.glob("*.swift"))
    texto = PBX.read_text(encoding="utf-8")
    c.check(texto.startswith("// !$*UTF8*$!") and "archiveVersion = 1;" in texto and "objectVersion = 56;" in texto,
            "project.pbxproj con cabecera UTF-8, archiveVersion 1 y objectVersion 56")

    try:
        esquema = ET.parse(ESQUEMA).getroot()
        workspace = ET.parse(WORKSPACE).getroot()
        c.check(workspace.tag == "Workspace" and "self:" in (WORKSPACE.read_text(encoding="utf-8")),
                "project.xcworkspace/contents.xcworkspacedata válido")
    except (ET.ParseError, OSError) as exc:
        c.check(False, f"Esquema o workspace XML inválidos: {exc}")
        esquema = None

    try:
        import openstep_parser
    except ImportError:
        openstep_parser = None

    if openstep_parser is not None:
        with PBX.open("r", encoding="utf-8") as fh:
            datos = openstep_parser.OpenStepDecoder.ParseFromFile(fh)
        objetos = datos.get("objects", {})
        raiz_id = datos.get("rootObject")
        c.check(isinstance(objetos, dict) and raiz_id in objetos and objetos[raiz_id].get("isa") == "PBXProject",
                "project.pbxproj se analiza como OpenStep válido con PBXProject raíz")
        proyecto = objetos.get(raiz_id, {})
        destinos = proyecto.get("targets", [])
        c.check(len(destinos) == 1 and objetos.get(destinos[0], {}).get("isa") == "PBXNativeTarget"
                and objetos[destinos[0]].get("name") == "NavegadorMovil",
                "Un único target nativo NavegadorMovil")
        target_id = destinos[0]
        target = objetos[target_id]
        producto = objetos.get(target.get("productReference"), {})
        c.check(objeto_texto(producto.get("path")) == "NavegadorMovil.app"
                and objeto_texto(target.get("productType")) == "com.apple.product-type.application",
                "Producto NavegadorMovil.app de tipo aplicación")

        fases = {objetos[fid].get("isa"): fid for fid in target.get("buildPhases", [])}
        refs_fuente = []
        for bfid in objetos.get(fases.get("PBXSourcesBuildPhase"), {}).get("files", []):
            bf = objetos.get(bfid, {})
            ref = objetos.get(bf.get("fileRef"), {})
            refs_fuente.append(objeto_texto(ref.get("path")))
        c.check(sorted(refs_fuente) == swift_files,
                f"Fase Sources incluye exactamente los 14 .swift ({len(refs_fuente)})")
        refs_recursos = []
        for bfid in objetos.get(fases.get("PBXResourcesBuildPhase"), {}).get("files", []):
            bf = objetos.get(bfid, {})
            ref = objetos.get(bf.get("fileRef"), {})
            refs_recursos.append(objeto_texto(ref.get("path")))
        c.check(refs_recursos == ["Assets.xcassets"], "Fase Resources incluye solo Assets.xcassets (Info.plist no se copia como recurso)")

        grupos_app = [v for v in objetos.values() if v.get("isa") == "PBXGroup" and objeto_texto(v.get("path")) == "NavegadorMovil"]
        hijos = sorted(objeto_texto(objetos.get(cid, {}).get("path")) for cid in (grupos_app[0].get("children", []) if grupos_app else []))
        c.check(hijos == sorted(swift_files + ["Assets.xcassets", "Info.plist"]),
                "Grupo NavegadorMovil contiene las fuentes, Assets.xcassets e Info.plist")

        ids_definidos = set(objetos)
        ids_usados = set(re.findall(r"\b[0-9A-F]{24}\b", texto))
        c.check(ids_usados <= ids_definidos, "Todas las referencias de 24 hex existen en objects")
        c.check(len(objetos) >= 40, f"Objetos del proyecto coherentes ({len(objetos)})")

        # Ajustes de compilación
        lista_proyecto = objetos.get(proyecto.get("buildConfigurationList"), {})
        lista_target = objetos.get(target.get("buildConfigurationList"), {})
        conf_proyecto = [objetos[cid].get("buildSettings", {}) for cid in lista_proyecto.get("buildConfigurations", [])]
        conf_target = [objetos[cid].get("buildSettings", {}) for cid in lista_target.get("buildConfigurations", [])]
        c.check(len(conf_proyecto) == 2 and len(conf_target) == 2, "Configuraciones Debug y Release para proyecto y target")
        c.check(all(objeto_texto(s.get("IPHONEOS_DEPLOYMENT_TARGET")) == "15.0"
                    and objeto_texto(s.get("SDKROOT")) == "iphoneos"
                    and objeto_texto(s.get("SWIFT_VERSION")) == "5.0" for s in conf_proyecto),
                "Proyecto: iOS 15.0, SDK iphoneos y Swift 5")
        esperado_target = {
            "MARKETING_VERSION": pc_config["VERSION"],
            "INFOPLIST_FILE": "NavegadorMovil/Info.plist",
            "PRODUCT_BUNDLE_IDENTIFIER": "com.navegadormovil.iphone",
            "CODE_SIGN_STYLE": "Automatic",
            "GENERATE_INFOPLIST_FILE": "NO",
            "SWIFT_VERSION": "5.0",
            "TARGETED_DEVICE_FAMILY": "1",
            "ASSETCATALOG_COMPILER_APPICON_NAME": "AppIcon",
            "ASSETCATALOG_COMPILER_GLOBAL_ACCENT_COLOR_NAME": "AccentColor",
        }
        c.check(all(objeto_texto(s.get(k)) == v for s in conf_target for k, v in esperado_target.items()),
                f"Target: versión {pc_config['VERSION']}, Info.plist, bundle id, firma automática, icono y solo iPhone")
        c.check((APP / "Info.plist").exists(), "INFOPLIST_FILE apunta a un archivo existente")
        if esquema is not None:
            referencias = esquema.findall(".//BuildableReference")
            c.check(bool(referencias) and all(
                r.get("BlueprintIdentifier") == target_id
                and r.get("BlueprintName") == "NavegadorMovil"
                and r.get("BuildableName") == "NavegadorMovil.app"
                and r.get("ReferencedContainer") == "container:NavegadorMovil.xcodeproj"
                for r in referencias
            ), "Esquema compartido NavegadorMovil.xcscheme apunta al target y proyecto correctos")
    else:
        print("  AVISO openstep-parser no disponible: se usan comprobaciones básicas de texto.")
        c.check(texto.count("{") == texto.count("}") and texto.count("(") == texto.count(")"),
                "Llaves y paréntesis equilibrados en project.pbxproj")
        todas_presentes = all(f"path = {nombre};" in texto for nombre in swift_files)
        c.check(todas_presentes, "Todos los .swift aparecen como PBXFileReference")
        for nombre in swift_files:
            if f"{nombre} in Sources" not in texto:
                c.check(False, f"Falta {nombre} en la fase Sources")
                break
        else:
            c.check(True, "Todos los .swift aparecen en la fase Sources")
        recursos = re.search(r"/\* Begin PBXResourcesBuildPhase section \*/(.*?)/\* End PBXResourcesBuildPhase section \*/", texto, re.S)
        c.check(bool(recursos) and "Assets.xcassets in Resources" in recursos.group(1)
                and "Info.plist" not in recursos.group(1),
                "Resources incluye Assets.xcassets y no Info.plist")
        c.check('MARKETING_VERSION = 1.2.0;' in texto and 'INFOPLIST_FILE = NavegadorMovil/Info.plist;' in texto,
                "Ajustes de versión e Info.plist presentes")
        if esquema is not None:
            refs = esquema.findall(".//BuildableReference")
            c.check(bool(refs) and all(r.get("BlueprintName") == "NavegadorMovil" for r in refs),
                    "Esquema compartido apunta al target NavegadorMovil")
    c.check("DEVELOPMENT_TEAM" not in texto, "Sin equipo de firma fijado (se elige en Xcode)")


def objeto_texto(valor) -> str:
    return "" if valor is None else str(valor)


def comprobar_textos(c: Comprobador, pc_config: dict) -> None:
    c.seccion("Versión, textos y README")
    main_swift = (APP / "BrowserViewController.swift").read_text(encoding="utf-8")
    ajustes_swift = (APP / "SettingsViewController.swift").read_text(encoding="utf-8")
    c.check("Versión 1.2.0 para iPhone" in main_swift, "«Acerca de» muestra la versión 1.2.0 para iPhone")
    c.check('subtitle: "1.2.0"' in ajustes_swift, "Ajustes muestra la versión 1.2.0")
    readme = RAIZ / "README.md"
    texto_readme = readme.read_text(encoding="utf-8") if readme.exists() else ""
    c.check(bool(texto_readme) and "1.2.0" in texto_readme and "Xcode" in texto_readme,
            "README.md presente con versión 1.2.0 e instrucciones de Xcode")
    c.check("Comentarios y sugerencias" in texto_readme and "am4437612@gmail.com" in texto_readme,
            "README documenta Comentarios y sugerencias y el correo privado")
    c.check("no se ha podido compilar" in texto_readme.lower(),
            "README indica claramente que no se ha podido compilar ni probar en iOS desde Windows")
    c.check("icono_ios.png" in texto_readme, "README enlaza la vista previa docs/icono_ios.png")
    # Restos de desarrollo
    restos = [p.name for p in RAIZ.rglob("*") if p.name in ("__pycache__", ".DS_Store", "build", "DerivedData")]
    c.check(not restos, "Sin carpetas temporales de compilación ni caché dentro del proyecto")


def comprobar_comentarios(c: Comprobador, pc_config: dict, store_swift: str, panels_swift: str,
                          settings_swift: str, browser_swift: str, pages_swift: str) -> None:
    """Paridad del apartado Comentarios y sugerencias con la app de PC."""
    c.seccion("Comentarios y sugerencias")
    email = pc_config.get("CONTACT_EMAIL")
    kinds = list(pc_config.get("COMMENT_KINDS") or [])
    max_len = pc_config.get("COMMENT_MAX_LENGTH")
    c.check(email == "am4437612@gmail.com", f"Correo de contacto de PC: {email}")
    c.check(f'static let contactEmail = "{email}"' in panels_swift,
            "El panel de iPhone usa el mismo correo de contacto que PC")
    m = re.search(r"static let kinds = \[(.*?)\]", panels_swift, re.S)
    kinds_swift = re.findall(r'"([^"]+)"', m.group(1)) if m else []
    c.check(kinds_swift == kinds and len(kinds) == 5, "Tipos de comentario idénticos a PC (5)")
    c.check(f"static let maxLength = {max_len}" in panels_swift,
            f"Límite de {max_len} caracteres igual que en PC")
    c.check("struct CommentEntry: Codable" in store_swift and "var comments: [CommentEntry]" in store_swift,
            "Store.swift define CommentEntry y la lista local de comentarios")
    c.check(all(f"func {nombre}(" in store_swift
                for nombre in ("addComment", "markCommentSent", "deleteComment", "clearComments")),
            "Store.swift permite añadir, marcar enviado, eliminar y borrar comentarios")
    c.check("comentarios.json" in store_swift, "Los comentarios se guardan en comentarios.json (Application Support)")
    c.check("final class CommentsViewController" in panels_swift and "UIApplication.shared.open" in panels_swift
            and "UIPasteboard.general" in panels_swift,
            "CommentsViewController abre el correo (mailto) y copia el mensaje al portapapeles")
    c.check('"Comentarios y sugerencias"' in browser_swift and "func openComments()" in browser_swift,
            "El menú de la app incluye «Comentarios y sugerencias»")
    c.check("case (3, 1):" in settings_swift and "CommentsViewController(store: store)" in settings_swift,
            "Ajustes → Acerca de abre Comentarios y sugerencias")
    c.check("mailto:\\(CommentMail.contactEmail)" in pages_swift,
            "La página de inicio enlaza con el correo privado (mailto)")
    c.check(bool(email) and email in browser_swift, "«Acerca de» muestra el correo de contacto privado")


def main() -> int:
    print("Verificación estática de NavegadoriPhone (Navegador Móvil 1.2.0)")
    faltan = [str(p) for p in (CONFIG_PC, SEGURIDAD_PC, APP) if not p.exists()]
    if faltan:
        print("Faltan archivos necesarios para verificar:\n  " + "\n  ".join(faltan))
        return 2

    pc_config = cargar_asignaciones_python(CONFIG_PC)
    pc_seguridad = cargar_asignaciones_python(SEGURIDAD_PC)
    catalog_swift = (APP / "Catalog.swift").read_text(encoding="utf-8")
    security_swift = (APP / "Security.swift").read_text(encoding="utf-8")
    urlutils_swift = (APP / "UrlUtils.swift").read_text(encoding="utf-8")
    store_swift = (APP / "Store.swift").read_text(encoding="utf-8")
    panels_swift = (APP / "Panels.swift").read_text(encoding="utf-8")
    settings_swift = (APP / "SettingsViewController.swift").read_text(encoding="utf-8")
    browser_swift = (APP / "BrowserViewController.swift").read_text(encoding="utf-8")
    pages_swift = (APP / "Pages.swift").read_text(encoding="utf-8")

    c = Comprobador()
    comprobar_sintaxis_swift(c)
    comprobar_paridad(c, pc_config, pc_seguridad, catalog_swift, security_swift, urlutils_swift)
    comprobar_info_y_assets(c, pc_config)
    comprobar_proyecto(c, pc_config)
    comprobar_textos(c, pc_config)
    comprobar_comentarios(c, pc_config, store_swift, panels_swift, settings_swift, browser_swift, pages_swift)

    print("\n" + "=" * 62)
    print(f"Comprobaciones superadas: {c.ok}")
    if c.fallos:
        print(f"Fallos: {len(c.fallos)}")
        for fallo in c.fallos:
            print("  - " + fallo)
        return 1
    print("Resultado: TODO OK (verificación estática; no sustituye a compilar en Xcode)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
