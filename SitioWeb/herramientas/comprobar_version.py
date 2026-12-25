#!/usr/bin/env python3
"""Comprueba si la web está al día respecto a la última release de GitHub.

Devuelve:
  0  si la versión de la web es igual o superior a la última release publicada,
  1  si hay una release más nueva en GitHub (la web debe actualizarse),
  2  si no se pudo consultar GitHub o leer js/datos.js.

Uso: python SitioWeb/herramientas/comprobar_version.py

En GitHub Actions se ejecuta con GITHUB_TOKEN y GITHUB_REPOSITORY; en local usa
el repositorio público am4437612-ctrl/navegador-movil sin token.
"""
from __future__ import annotations

import json
import os
import re
import sys
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
DATOS = RAIZ / "js" / "datos.js"
REPO = os.environ.get("GITHUB_REPOSITORY", "am4437612-ctrl/navegador-movil")


def tupla(version: str) -> tuple[int, int, int]:
    partes = [int(x) for x in re.findall(r"\d+", str(version))[:3]]
    return tuple(partes + [0] * (3 - len(partes)))  # type: ignore[return-value]


def main() -> int:
    try:
        datos = DATOS.read_text(encoding="utf-8")
    except OSError as exc:
        print(f"No se pudo leer {DATOS}: {exc}")
        return 2
    m = re.search(r'"versionPc":\s*"([^"]+)"', datos)
    if not m:
        print("No se encontró versionPc en SitioWeb/js/datos.js")
        return 2
    version_web = m.group(1)

    cabeceras = {"Accept": "application/vnd.github+json", "User-Agent": "NavegadorMovil-ComprobarVersion"}
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        cabeceras["Authorization"] = "Bearer " + token
    try:
        req = urllib.request.Request(
            f"https://api.github.com/repos/{REPO}/releases?per_page=20", headers=cabeceras
        )
        with urllib.request.urlopen(req, timeout=30) as r:
            releases = json.load(r)
    except Exception as exc:  # noqa: BLE001
        print(f"No se pudo consultar GitHub: {exc}")
        return 2

    publicadas = [r for r in releases if not r.get("draft") and not r.get("prerelease")]
    if not publicadas:
        print(f"Versión en la web: {version_web}. No hay releases publicadas todavía.")
        return 0

    ultima = publicadas[0]
    tag = str(ultima.get("tag_name") or "").lstrip("vV")
    pc = ios = 0
    for rel in publicadas:
        for asset in rel.get("assets", []):
            nombre = str(asset.get("name") or "")
            if nombre.startswith("NavegadorMovil-PC-"):
                pc += int(asset.get("download_count") or 0)
            elif nombre.startswith("NavegadorMovil-iPhone-"):
                ios += int(asset.get("download_count") or 0)
    print(f"Versión en la web: {version_web} · última release en GitHub: {tag}")
    print(f"Descargas acumuladas en GitHub: PC {pc} · iPhone {ios} · total {pc + ios}")
    if tupla(tag) > tupla(version_web):
        mensaje = (
            f"Hay una versión nueva en GitHub ({tag}) y la web sigue en {version_web}. "
            "Actualiza SitioWeb/ y vuelve a publicar."
        )
        print("AVISO:", mensaje)
        resumen = os.environ.get("GITHUB_STEP_SUMMARY")
        if resumen:
            with open(resumen, "a", encoding="utf-8") as fh:
                fh.write(
                    "## Hay una versión nueva publicada\n\n"
                    f"- Web: `{version_web}`\n- GitHub: `{tag}`\n\n{mensaje}\n"
                )
        return 1
    print("La web está al día.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
