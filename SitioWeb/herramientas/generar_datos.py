#!/usr/bin/env python3
"""Genera SitioWeb/js/datos.js a partir de la app de PC y del Info.plist de iPhone.

No importa PySide6: lee las constantes de config.py y security.py con ``ast``.
Uso: python SitioWeb/herramientas/generar_datos.py
"""
from __future__ import annotations

import ast
import json
import plistlib
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
REPO = RAIZ.parent
CONFIG_PC = REPO / "NavegadorMovil" / "browser" / "config.py"
SEGURIDAD_PC = REPO / "NavegadorMovil" / "browser" / "security.py"
INFO_IPHONE = REPO / "NavegadoriPhone" / "NavegadorMovil" / "Info.plist"
SALIDA = RAIZ / "js" / "datos.js"


def _literal(nodo: ast.AST, entorno: dict):
    if isinstance(nodo, ast.Constant):
        return nodo.value
    if isinstance(nodo, ast.Name) and nodo.id in entorno:
        return entorno[nodo.id]
    if isinstance(nodo, ast.Dict):
        return {_literal(k, entorno): _literal(v, entorno) for k, v in zip(nodo.keys, nodo.values)}
    if isinstance(nodo, (ast.List, ast.Tuple)):
        return [_literal(v, entorno) for v in nodo.elts]
    if isinstance(nodo, ast.Set):
        return list({_literal(v, entorno) for v in nodo.elts})
    if isinstance(nodo, ast.UnaryOp) and isinstance(nodo.op, (ast.USub, ast.UAdd)):
        valor = _literal(nodo.operand, entorno)
        return -valor if isinstance(nodo.op, ast.USub) else valor
    raise ValueError(f"No se puede evaluar {type(nodo).__name__}")


def constantes(path: Path) -> dict:
    arbol = ast.parse(path.read_text(encoding="utf-8"))
    valores: dict = {}
    for nodo in arbol.body:
        objetivo = valor = None
        if isinstance(nodo, ast.Assign) and len(nodo.targets) == 1 and isinstance(nodo.targets[0], ast.Name):
            objetivo, valor = nodo.targets[0].id, nodo.value
        elif isinstance(nodo, ast.AnnAssign) and isinstance(nodo.target, ast.Name) and nodo.value is not None:
            objetivo, valor = nodo.target.id, nodo.value
        if objetivo is None or valor is None:
            continue
        try:
            valores[objetivo] = _literal(valor, valores)
        except (ValueError, KeyError):
            continue
    return valores


def main() -> int:
    pc = constantes(CONFIG_PC)
    seguridad = constantes(SEGURIDAD_PC)
    info = plistlib.loads(INFO_IPHONE.read_bytes())

    apps = [
        {
            "name": str(a["name"]),
            "url": str(a["url"]),
            "category": str(a["category"]),
            "color": str(a["color"]),
            "glyph": str(a["glyph"]),
            "default": bool(a["default"]),
        }
        for a in pc["APP_CATALOG"]
    ]
    motores = [
        {"id": clave, "name": str(datos["name"]), "template": str(datos["url"])}
        for clave, datos in pc["SEARCH_ENGINES"].items()
    ]
    datos = {
        "versionPc": pc["VERSION"],
        "versionIphone": str(info["CFBundleShortVersionString"]),
        "appName": pc["APP_NAME"],
        "apps": apps,
        "categories": list(pc["APP_CATEGORIES"]),
        "customCategory": pc["CUSTOM_APP_CATEGORY"],
        "searchEngines": motores,
        "defaultSearchEngine": pc["DEFAULT_SEARCH_ENGINE"],
        "trackerDomains": list(seguridad["TRACKER_DOMAINS"]),
    }
    assert len(apps) == 37 and len(datos["categories"]) == 9
    assert len(datos["trackerDomains"]) == 44 and len(motores) == 6

    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    texto = (
        "// Archivo generado por herramientas/generar_datos.py; no editar a mano.\n"
        "// Fuente: NavegadorMovil/browser/config.py, security.py y NavegadoriPhone/Info.plist.\n"
        "window.NAVEGADOR_DATOS = "
        + json.dumps(datos, ensure_ascii=False, indent=2)
        + ";\n"
    )
    SALIDA.write_text(texto, encoding="utf-8", newline="\n")
    print(f"Generado {SALIDA} · {len(apps)} apps · {len(motores)} buscadores · {len(datos['trackerDomains'])} rastreadores")
    print(f"Versión PC {datos['versionPc']} · iPhone {datos['versionIphone']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
