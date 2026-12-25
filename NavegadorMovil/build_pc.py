"""Compila Navegador Móvil como aplicación de Windows (.exe) con PyInstaller.

Genera:
  dist/NavegadorMovil/NavegadorMovil.exe   aplicación portable (carpeta completa)
  dist/NavegadorMovil-PC-1.2.0.zip         paquete con instalador para llevar a otro PC

Uso:
    .\\.venv\\Scripts\\python.exe build_pc.py
"""

from __future__ import annotations

import os
import re
import shutil
import struct
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
BUILD = ROOT / "build" / "pc"
DIST = ROOT / "dist"
INSTALADOR = ROOT / "instalador"
APP_ID = "NavegadorMovil"
VERSION = "1.2.0"
NOMBRE_PAQUETE = f"{APP_ID}-PC-{VERSION}"


def crear_icono(destino: Path) -> None:
    """Dibuja el logotipo de la app (browser.icons) en un .ico multirresolución."""
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from PySide6.QtCore import QBuffer, QIODevice, Qt
    from PySide6.QtGui import QGuiApplication
    from browser import icons

    _app = QGuiApplication.instance() or QGuiApplication([])
    tamanos = (16, 24, 32, 48, 64, 128, 256)
    frames: list[tuple[int, bytes]] = []
    for tam in tamanos:
        imagen = icons.logo_pixmap(tam).toImage().scaled(
            tam, tam,
            Qt.AspectRatioMode.IgnoreAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        buffer = QBuffer()
        buffer.open(QIODevice.OpenModeFlag.WriteOnly)
        imagen.save(buffer, "PNG")
        frames.append((tam, bytes(buffer.data())))

    cabecera = struct.pack("<HHH", 0, 1, len(frames))
    offset = 6 + 16 * len(frames)
    entradas = bytearray()
    for tam, data in frames:
        lado = 0 if tam >= 256 else tam
        entradas += struct.pack("<BBBBHHII", lado, lado, 0, 0, 1, 32, len(data), offset)
        offset += len(data)
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_bytes(cabecera + bytes(entradas) + b"".join(data for _, data in frames))


def compilar() -> Path:
    icono = ASSETS / f"{APP_ID}.ico"
    version = ASSETS / "version_info.txt"
    crear_icono(icono)
    print(f"Icono generado: {icono.relative_to(ROOT)}")

    from PyInstaller.__main__ import run as pyinstaller

    print("Empaquetando la aplicación con PyInstaller (puede tardar unos minutos)...")
    pyinstaller([
        str(ROOT / "main.py"),
        "--name", APP_ID,
        "--windowed",
        "--noconfirm",
        "--clean",
        "--icon", str(icono),
        "--version-file", str(version),
        "--distpath", str(DIST),
        "--workpath", str(BUILD / "trabajo"),
        "--specpath", str(BUILD),
        "--exclude-module", "tkinter",
        "--log-level", "WARN",
    ])
    exe = DIST / APP_ID / f"{APP_ID}.exe"
    if not exe.exists():
        raise SystemExit("ERROR: PyInstaller no generó el ejecutable.")
    print(f"Aplicación portable: {exe}")
    return exe


# Módulos QML que la app no usa (PyInstaller recoge todo el árbol QML de QtQuick).
_QML_EXCLUIDOS = {
    "QtQuick3D", "Qt3D", "QtGraphs", "QtGraphs2D", "QtCharts", "QtDataVisualization",
    "QtLocation", "QtMultimedia", "QtRemoteObjects", "QtScxml", "QtSensors", "QtTest",
    "QtTextToSpeech", "QtWebSockets", "QtWebView",
}
_QML_QUICK_EXCLUIDOS = {
    "VirtualKeyboard", "Scene3D", "Scene2D", "Particles", "Timeline", "Effects", "tooling",
}


def depurar_app(app_dir: Path) -> None:
    """Quita recursos de depuración, idiomas no usados y DLL de Qt que la app no carga.

    La carpeta portable pesa ~560 MB porque PyInstaller recoge todo Qt (Quick3D, Gráficas,
    Multimedia, traducciones de 50 idiomas, recursos de depuración de Chromium...). Aquí se
    deja solo lo que la aplicación usa de verdad.
    """
    import pefile

    interno = app_dir / "_internal"
    pyside = interno / "PySide6"
    ahorro = 0

    def borrar(ruta: Path) -> int:
        nonlocal ahorro
        if ruta.is_dir():
            tam = sum(f.stat().st_size for f in ruta.rglob("*") if f.is_file())
            shutil.rmtree(ruta, ignore_errors=True)
        elif ruta.exists():
            tam = ruta.stat().st_size
            ruta.unlink()
        else:
            return 0
        ahorro += tam
        return tam

    # Recursos de Chromium: variantes .debug (devtools incluidas) y pak de devtools.
    recursos = pyside / "resources"
    if recursos.is_dir():
        for f in list(recursos.iterdir()):
            nombre = f.name.lower()
            if f.is_file() and ("devtools" in nombre or nombre.endswith((".debug.pak", ".debug.bin"))):
                borrar(f)

    # Traducciones: la interfaz es fija en español; Qt solo necesita es/en.
    trad = pyside / "translations"
    if trad.is_dir():
        for f in list(trad.iterdir()):
            if f.is_file() and f.suffix.lower() == ".qm" and not re.search(r"_(es|en)\.qm$", f.name, re.I):
                borrar(f)
    locales = trad / "qtwebengine_locales"
    if locales.is_dir():
        for f in list(locales.iterdir()):
            if f.is_file() and f.suffix.lower() == ".pak" and f.name not in ("es.pak", "es-419.pak", "en-US.pak", "en-GB.pak"):
                borrar(f)

    # Módulos QML que no se usan (arrastran Quick3D, Gráficas, Multimedia, etc.).
    qml = pyside / "qml"
    for nombre in _QML_EXCLUIDOS:
        borrar(qml / nombre)
    for nombre in _QML_QUICK_EXCLUIDOS:
        borrar(qml / "QtQuick" / nombre)
    borrar(pyside / "plugins" / "qmltooling")

    def excluido(f: Path) -> bool:
        if not f.is_relative_to(qml):
            return False
        partes = f.relative_to(qml).parts
        if not partes:
            return False
        if partes[0] in _QML_EXCLUIDOS:
            return True
        return partes[0] == "QtQuick" and len(partes) > 1 and partes[1] in _QML_QUICK_EXCLUIDOS

    # Cierre de dependencias PE: todo .dll/.pyd/.exe que queda es raíz salvo las DLL Qt6,
    # que se conservan solo si alguna raíz (o cadena de dependencias) las importa.
    importados: dict[str, set[str]] = {}
    rutas: dict[str, Path] = {}
    for f in pyside.rglob("*"):
        if not f.is_file() or f.suffix.lower() not in (".dll", ".pyd", ".exe") or excluido(f):
            continue
        try:
            pe = pefile.PE(str(f), fast_load=True)
            pe.parse_data_directories(directories=[
                pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_IMPORT"],
                pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_DELAY_IMPORT"],
            ])
            deps: set[str] = set()
            for atributo in ("DIRECTORY_ENTRY_IMPORT", "DIRECTORY_ENTRY_DELAY_IMPORT"):
                for entrada in getattr(pe, atributo, []) or []:
                    deps.add(entrada.dll.decode("ascii", "replace").lower())
            pe.close()
        except Exception:
            continue
        clave = f.name.lower()
        importados[clave] = deps
        rutas[clave] = f

    dll_qt = {n for n in importados if n.startswith("qt6") and n.endswith(".dll")}
    alcanzados = {n for n in importados if n not in dll_qt}
    pila = list(alcanzados)
    while pila:
        actual = pila.pop()
        for dep in importados.get(actual, ()):
            if dep in importados and dep not in alcanzados:
                alcanzados.add(dep)
                pila.append(dep)

    for nombre in sorted(dll_qt - alcanzados):
        borrar(rutas[nombre])

    # Carpetas vacías tras el recorte.
    for carpeta in sorted((p for p in pyside.rglob("*") if p.is_dir()), key=lambda p: len(p.parts), reverse=True):
        try:
            if not any(carpeta.iterdir()):
                carpeta.rmdir()
        except OSError:
            pass

    print(f"Depuración: {ahorro / 1048576:.1f} MB eliminados "
          f"({len(dll_qt - alcanzados)} DLL de Qt sin uso, traducciones y recursos de depuración)")
    print(f"Tamaño final de la aplicación: {sum(f.stat().st_size for f in app_dir.rglob('*') if f.is_file()) / 1048576:.1f} MB")


def empaquetar() -> Path:
    """Crea el ZIP con el instalador y una copia portable de la aplicación."""
    paquete = BUILD / "paquete" / NOMBRE_PAQUETE
    if paquete.exists():
        shutil.rmtree(paquete)
    paquete.mkdir(parents=True)
    shutil.copytree(DIST / APP_ID, paquete / APP_ID)
    for origen, nombre in (
        ("instalar.bat", "Instalar Navegador Movil.bat"),
        ("desinstalar.bat", "Desinstalar Navegador Movil.bat"),
        ("accesos.ps1", "accesos.ps1"),
        ("LEEME.txt", "LEEME.txt"),
    ):
        shutil.copyfile(INSTALADOR / origen, paquete / nombre)

    zip_path = DIST / f"{NOMBRE_PAQUETE}.zip"
    if zip_path.exists():
        zip_path.unlink()
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for archivo in sorted(paquete.rglob("*")):
            if archivo.is_file():
                zf.write(archivo, f"{NOMBRE_PAQUETE}/{archivo.relative_to(paquete).as_posix()}")
    print(f"Paquete con instalador: {zip_path}")
    return zip_path


def main() -> int:
    exe = compilar()
    depurar_app(exe.parent)
    empaquetar()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
