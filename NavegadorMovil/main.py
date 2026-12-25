"""Punto de entrada de Navegador Móvil."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# Qt WebEngine debe importarse antes de crear QApplication.
from PySide6.QtWebEngineWidgets import QWebEngineView  # noqa: E402,F401
from PySide6.QtCore import QCoreApplication, Qt  # noqa: E402
from PySide6.QtGui import QIcon  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from browser import icons  # noqa: E402
from browser.config import APP_ID, APP_NAME, VERSION  # noqa: E402
from browser.mainwindow import MainWindow  # noqa: E402


def create_application(argv: list[str] | None = None) -> QApplication:
    """Crea la QApplication con la configuración común (también usada en pruebas)."""
    args = list(sys.argv if argv is None else argv)
    QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts, True)
    app = QApplication(args)
    app.setStyle("Fusion")
    app.setApplicationName(APP_ID)
    app.setApplicationVersion(VERSION)
    app.setOrganizationName(APP_ID)
    app.setApplicationDisplayName(APP_NAME)
    app.setWindowIcon(QIcon(icons.logo_pixmap(64)))
    return app


def main(argv: list[str] | None = None) -> int:
    app = create_application(argv)
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
