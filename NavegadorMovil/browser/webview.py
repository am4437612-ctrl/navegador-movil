"""Página web personalizada: diálogos en español, permisos, ventanas emergentes y archivos."""

from __future__ import annotations

import os
import sys

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWebEngineCore import QWebEnginePage
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import QFileDialog, QInputDialog, QLineEdit

from .config import APP_NAME, EXTERNAL_SCHEMES
from .widgets import confirm, message


class MobileWebPage(QWebEnginePage):
    """QWebEnginePage con comportamiento de navegador móvil."""

    def __init__(self, profile, view: QWebEngineView, controller):
        super().__init__(profile, view)
        self._view = view
        self._controller = controller

    # ------------------------------------------------------------------ #
    # Ventanas emergentes (target=_blank, window.open…)
    # ------------------------------------------------------------------ #
    def createWindow(self, window_type):  # noqa: N802
        try:
            return self._controller.create_popup_page(self, window_type)
        except Exception:
            return None

    # ------------------------------------------------------------------ #
    # Esquemas externos (mailto:, tel:, whatsapp:…) y navegación
    # ------------------------------------------------------------------ #
    def acceptNavigationRequest(self, url: QUrl, nav_type, is_main_frame: bool) -> bool:  # noqa: N802
        if url.scheme().lower() in EXTERNAL_SCHEMES:
            QDesktopServices.openUrl(url)
            return False
        return super().acceptNavigationRequest(url, nav_type, is_main_frame)

    # ------------------------------------------------------------------ #
    # Diálogos de JavaScript
    # ------------------------------------------------------------------ #
    @staticmethod
    def _origin_name(origin) -> str:
        try:
            host = origin.host() if hasattr(origin, "host") else ""
            if not host and isinstance(origin, str):
                host = QUrl(origin).host()
            if host:
                return host
        except Exception:
            pass
        return APP_NAME

    def javaScriptAlert(self, securityOrigin, msg: str) -> None:  # noqa: N802
        message(self._view.window(), f"Mensaje de {self._origin_name(securityOrigin)}", msg)

    def javaScriptConfirm(self, securityOrigin, msg: str) -> bool:  # noqa: N802
        return confirm(
            self._view.window(),
            f"Confirmar en {self._origin_name(securityOrigin)}",
            msg,
            "Aceptar",
        )

    def javaScriptPrompt(self, securityOrigin, msg: str, defaultValue: str):  # noqa: N802
        text, ok = QInputDialog.getText(
            self._view.window(),
            f"{self._origin_name(securityOrigin)} pregunta",
            msg,
            QLineEdit.EchoMode.Normal,
            defaultValue or "",
        )
        return bool(ok), text

    def javaScriptConsoleMessage(self, level, message: str, lineNumber: int, sourceID: str) -> None:  # noqa: N802
        if os.environ.get("NAVEGADOR_MOVIL_DEBUG"):
            print(f"[js:{level.name}] {message} ({sourceID}:{lineNumber})", file=sys.stderr)

    # ------------------------------------------------------------------ #
    # Selección de archivos para <input type="file">
    # ------------------------------------------------------------------ #
    def chooseFiles(self, mode, oldFiles, acceptedMimeTypes):  # noqa: N802
        parent = self._view.window()
        try:
            FSM = QWebEnginePage.FileSelectionMode
            if mode == FSM.FileSelectOpenMultiple:
                files, _ = QFileDialog.getOpenFileNames(parent, "Seleccionar archivos")
                return list(files)
            if mode == FSM.FileSelectUploadFolder:
                folder = QFileDialog.getExistingDirectory(parent, "Seleccionar carpeta")
                return [folder] if folder else []
            if mode == FSM.FileSelectSave:
                path, _ = QFileDialog.getSaveFileName(parent, "Guardar archivo")
                return [path] if path else []
            path, _ = QFileDialog.getOpenFileName(parent, "Seleccionar archivo")
            return [path] if path else []
        except Exception:
            return []
