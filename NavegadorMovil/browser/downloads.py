"""Gestión de descargas: archivos, progreso, pausa/reanudar y historial."""

from __future__ import annotations

import os
import re
import time
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import QObject, QStandardPaths, QTimer, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWebEngineCore import QWebEngineDownloadRequest

from .storage import Database

_RESERVED = {"CON", "PRN", "AUX", "NUL"} | {f"COM{i}" for i in range(1, 10)} | {f"LPT{i}" for i in range(1, 10)}
_INVALID_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')

ACTIVE_STATES = ("progress", "paused")


def safe_filename(name: str) -> str:
    name = (name or "").replace("\\", "/").split("/")[-1].strip()
    name = _INVALID_CHARS.sub("_", name)
    name = name.rstrip(" .")
    if not name or name in (".", ".."):
        name = "descarga"
    stem, ext = os.path.splitext(name)
    if stem.upper() in _RESERVED:
        name = "_" + name
        stem, ext = os.path.splitext(name)
    if len(name) > 150:
        name = stem[: max(1, 150 - len(ext))] + ext
    return name


def unique_filename(directory: Path, filename: str) -> str:
    candidate = filename
    if not (directory / candidate).exists():
        return candidate
    stem, ext = os.path.splitext(filename)
    for n in range(1, 10000):
        candidate = f"{stem} ({n}){ext}"
        if not (directory / candidate).exists():
            return candidate
    return f"{stem} ({int(time.time())}){ext}"


@dataclass
class DownloadEntry:
    id: int | None
    filename: str
    path: str
    url: str
    total: int
    received: int
    state: str
    created_at: int
    request: QWebEngineDownloadRequest | None = None

    @property
    def is_active(self) -> bool:
        return self.state in ACTIVE_STATES


class DownloadManager(QObject):
    changed = Signal()
    message = Signal(str)

    def __init__(
        self,
        db: Database,
        profiles: list,
        download_dir: str | Path | None = None,
        parent: QObject | None = None,
    ):
        super().__init__(parent)
        self.db = db
        self._download_dir = Path(download_dir) if download_dir else self._default_dir()
        try:
            self._download_dir.mkdir(parents=True, exist_ok=True)
        except OSError:
            pass

        # Las descargas que quedaron a medias en una sesión anterior ya no se pueden reanudar.
        self.db.mark_unfinished_downloads_interrupted()
        self._entries: list[DownloadEntry] = [
            DownloadEntry(
                id=row["id"],
                filename=row["filename"],
                path=row["path"],
                url=row["url"],
                total=row["total_bytes"],
                received=row["received_bytes"],
                state=row["state"],
                created_at=row["created_at"],
            )
            for row in self.db.list_downloads(100)
        ]

        for profile in profiles:
            profile.downloadRequested.connect(self._on_download_requested)

        self._last_emit = 0.0
        self._emit_timer = QTimer(self)
        self._emit_timer.setSingleShot(True)
        self._emit_timer.setInterval(130)
        self._emit_timer.timeout.connect(self._flush_progress)

    @staticmethod
    def _default_dir() -> Path:
        loc = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DownloadLocation)
        if loc:
            return Path(loc)
        return Path.home() / "Downloads"

    @property
    def download_dir(self) -> Path:
        return self._download_dir

    def entries(self) -> list[DownloadEntry]:
        return list(self._entries)

    def entry_by_id(self, entry_id: int) -> DownloadEntry | None:
        for entry in self._entries:
            if entry.id == entry_id:
                return entry
        return None

    # ------------------------------------------------------------------ #
    # Recepción de descargas de Chromium
    # ------------------------------------------------------------------ #
    def _on_download_requested(self, request: QWebEngineDownloadRequest) -> None:
        try:
            suggested = request.suggestedFileName() or "descarga"
            filename = safe_filename(suggested)
            try:
                self._download_dir.mkdir(parents=True, exist_ok=True)
            except OSError as exc:
                self.message.emit(f"No se pudo crear la carpeta de descargas: {exc}")
                request.cancel()
                return
            final_name = unique_filename(self._download_dir, filename)
            request.setDownloadDirectory(str(self._download_dir))
            request.setDownloadFileName(final_name)

            entry = DownloadEntry(
                id=None,
                filename=final_name,
                path=str(self._download_dir / final_name),
                url=request.url().toString(),
                total=max(0, int(request.totalBytes())),
                received=max(0, int(request.receivedBytes())),
                state="progress",
                created_at=int(time.time()),
                request=request,
            )
            entry.id = self.db.add_download(
                entry.filename, entry.path, entry.url, entry.total, entry.received, entry.state, ts=entry.created_at
            )
            self._entries.insert(0, entry)

            request.receivedBytesChanged.connect(lambda e=entry: self._on_progress(e))
            request.totalBytesChanged.connect(lambda e=entry: self._on_progress(e))
            request.isPausedChanged.connect(lambda e=entry: self._on_paused(e))
            request.stateChanged.connect(lambda state, e=entry: self._on_state(e, state))
            request.accept()

            self.message.emit(f"Descarga iniciada: {final_name}")
            self.changed.emit()
        except RuntimeError:
            pass

    def _on_progress(self, entry: DownloadEntry) -> None:
        req = entry.request
        if req is None:
            return
        try:
            entry.received = max(0, int(req.receivedBytes()))
            entry.total = max(0, int(req.totalBytes()))
        except RuntimeError:
            return
        if entry.state == "progress":
            self._schedule_changed()

    def _on_paused(self, entry: DownloadEntry) -> None:
        req = entry.request
        if req is None or entry.state not in ACTIVE_STATES:
            return
        try:
            paused = req.isPaused()
        except RuntimeError:
            return
        entry.state = "paused" if paused else "progress"
        if entry.id is not None:
            self.db.update_download(entry.id, state=entry.state)
        self.changed.emit()

    def _on_state(self, entry: DownloadEntry, state) -> None:
        DS = QWebEngineDownloadRequest.DownloadState
        if state == DS.DownloadCompleted:
            new_state = "completed"
        elif state == DS.DownloadCancelled:
            new_state = "cancelled"
        elif state == DS.DownloadInterrupted:
            new_state = "interrupted"
        elif state == DS.DownloadInProgress:
            req = entry.request
            try:
                new_state = "paused" if (req is not None and req.isPaused()) else "progress"
            except RuntimeError:
                new_state = "progress"
        else:
            return

        req = entry.request
        if req is not None:
            try:
                entry.received = max(0, int(req.receivedBytes()))
                entry.total = max(0, int(req.totalBytes()))
                name = req.downloadFileName()
                if name:
                    entry.filename = name
                directory = req.downloadDirectory()
                if directory:
                    entry.path = str(Path(directory) / entry.filename)
            except RuntimeError:
                pass

        entry.state = new_state
        if new_state not in ACTIVE_STATES:
            entry.request = None
        if entry.id is not None:
            self.db.update_download(
                entry.id,
                state=entry.state,
                received_bytes=entry.received,
                total_bytes=entry.total,
                filename=entry.filename,
                path=entry.path,
            )
        if new_state == "completed":
            self.message.emit(f"Descarga completada: {entry.filename}")
        elif new_state == "interrupted":
            self.message.emit(f"Descarga interrumpida: {entry.filename}")
        elif new_state == "cancelled":
            self.message.emit(f"Descarga cancelada: {entry.filename}")
        self._last_emit = time.monotonic()
        self.changed.emit()

    def _schedule_changed(self) -> None:
        now = time.monotonic()
        if now - self._last_emit >= 0.12:
            self._last_emit = now
            self.changed.emit()
        elif not self._emit_timer.isActive():
            self._emit_timer.start()

    def _flush_progress(self) -> None:
        if any(e.state == "progress" for e in self._entries):
            self._last_emit = time.monotonic()
            self.changed.emit()

    # ------------------------------------------------------------------ #
    # Acciones del usuario
    # ------------------------------------------------------------------ #
    def toggle_pause(self, entry: DownloadEntry) -> None:
        req = entry.request
        if req is None:
            return
        try:
            if req.isPaused():
                req.resume()
                entry.state = "progress"
            else:
                req.pause()
                entry.state = "paused"
        except RuntimeError:
            return
        if entry.id is not None:
            self.db.update_download(entry.id, state=entry.state)
        self.changed.emit()

    def cancel(self, entry: DownloadEntry) -> None:
        req = entry.request
        if req is not None:
            try:
                req.cancel()
            except RuntimeError:
                pass
        if entry.state in ACTIVE_STATES:
            entry.state = "cancelled"
            entry.request = None
            if entry.id is not None:
                self.db.update_download(entry.id, state="cancelled", received_bytes=entry.received)
            self.changed.emit()

    def remove(self, entry: DownloadEntry) -> None:
        if entry.is_active:
            return
        if entry in self._entries:
            self._entries.remove(entry)
        if entry.id is not None:
            self.db.delete_download(entry.id)
        self.changed.emit()

    def open_file(self, entry: DownloadEntry) -> None:
        path = Path(entry.path)
        if path.exists():
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))
        else:
            self.message.emit("El archivo ya no está disponible")

    def open_folder(self, entry: DownloadEntry | None = None) -> None:
        directory = Path(entry.path).parent if entry is not None else self._download_dir
        try:
            directory.mkdir(parents=True, exist_ok=True)
        except OSError:
            pass
        if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(directory))):
            self.message.emit("No se pudo abrir la carpeta de descargas")

    def shutdown(self) -> None:
        """Marca como interrumpidas las descargas activas al cerrar la aplicación."""
        for entry in self._entries:
            if entry.state in ACTIVE_STATES:
                entry.state = "interrupted"
                if entry.id is not None:
                    self.db.update_download(entry.id, state="interrupted", received_bytes=entry.received)
                if entry.request is not None:
                    try:
                        entry.request.cancel()
                    except RuntimeError:
                        pass
                    entry.request = None
