"""Persistencia local (SQLite): historial, marcadores, descargas y ajustes."""

from __future__ import annotations

import sqlite3
import time
from pathlib import Path
from typing import Any

from .config import DEFAULT_SETTINGS, MAX_HISTORY_ROWS

_SCHEMA = """
CREATE TABLE IF NOT EXISTS history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    url TEXT NOT NULL,
    title TEXT NOT NULL DEFAULT '',
    visited_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_history_visited ON history(visited_at DESC);
CREATE INDEX IF NOT EXISTS idx_history_url ON history(url);

CREATE TABLE IF NOT EXISTS bookmarks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    url TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL DEFAULT '',
    created_at INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS downloads (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    filename TEXT NOT NULL,
    path TEXT NOT NULL,
    url TEXT NOT NULL DEFAULT '',
    total_bytes INTEGER NOT NULL DEFAULT 0,
    received_bytes INTEGER NOT NULL DEFAULT 0,
    state TEXT NOT NULL DEFAULT 'progress',
    created_at INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS apps (
    url TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT '',
    color TEXT NOT NULL DEFAULT '#3566F0',
    glyph TEXT NOT NULL DEFAULT '?',
    pinned INTEGER NOT NULL DEFAULT 0,
    is_custom INTEGER NOT NULL DEFAULT 0,
    position INTEGER NOT NULL DEFAULT 0,
    created_at INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS site_permissions (
    origin TEXT NOT NULL,
    permission TEXT NOT NULL,
    decision TEXT NOT NULL,
    updated_at INTEGER NOT NULL,
    PRIMARY KEY (origin, permission)
);

CREATE TABLE IF NOT EXISTS comments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    kind TEXT NOT NULL DEFAULT 'Sugerencia',
    message TEXT NOT NULL,
    contact TEXT NOT NULL DEFAULT '',
    created_at INTEGER NOT NULL,
    sent INTEGER NOT NULL DEFAULT 0
);
"""

_DOWNLOAD_FIELDS = {"filename", "path", "url", "total_bytes", "received_bytes", "state"}


def _like_pattern(text: str) -> str:
    escaped = text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


class Database:
    """Capa de acceso a datos. Todas las operaciones se hacen en el hilo principal."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(self.path))
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(_SCHEMA)
        self.conn.commit()

    def close(self) -> None:
        try:
            self.conn.commit()
            self.conn.close()
        except sqlite3.Error:
            pass

    # ------------------------------------------------------------------ #
    # Ajustes
    # ------------------------------------------------------------------ #
    def get_setting(self, key: str, default: str | None = None) -> str | None:
        row = self.conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
        if row is not None:
            return row["value"]
        if default is not None:
            return default
        return DEFAULT_SETTINGS.get(key)

    def set_setting(self, key: str, value: str) -> None:
        with self.conn:
            self.conn.execute(
                "INSERT INTO settings(key, value) VALUES(?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (key, str(value)),
            )

    def all_settings(self) -> dict[str, str]:
        data = dict(DEFAULT_SETTINGS)
        for row in self.conn.execute("SELECT key, value FROM settings"):
            data[row["key"]] = row["value"]
        return data

    # ------------------------------------------------------------------ #
    # Historial
    # ------------------------------------------------------------------ #
    def add_visit(self, url: str, title: str = "", ts: int | None = None) -> int:
        ts = int(ts if ts is not None else time.time())
        with self.conn:
            cur = self.conn.execute(
                "INSERT INTO history(url, title, visited_at) VALUES(?, ?, ?)",
                (url, title or "", ts),
            )
            return int(cur.lastrowid)

    def update_visit_title(self, visit_id: int, title: str) -> None:
        if not title:
            return
        with self.conn:
            self.conn.execute("UPDATE history SET title = ? WHERE id = ?", (title, visit_id))

    def recent_visits(self, limit: int = MAX_HISTORY_ROWS, query: str | None = None) -> list[dict[str, Any]]:
        limit = max(1, int(limit))
        if query and query.strip():
            pattern = _like_pattern(query.strip())
            rows = self.conn.execute(
                "SELECT id, url, title, visited_at FROM history "
                "WHERE title LIKE ? ESCAPE '\\' OR url LIKE ? ESCAPE '\\' "
                "ORDER BY visited_at DESC, id DESC LIMIT ?",
                (pattern, pattern, limit),
            ).fetchall()
        else:
            rows = self.conn.execute(
                "SELECT id, url, title, visited_at FROM history "
                "ORDER BY visited_at DESC, id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]

    def recent_unique(self, limit: int = 4) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            "SELECT url, title, MAX(visited_at) AS visited_at, COUNT(*) AS visits "
            "FROM history GROUP BY url ORDER BY visited_at DESC LIMIT ?",
            (max(1, int(limit)),),
        ).fetchall()
        return [dict(r) for r in rows]

    def top_sites(self, limit: int = 4) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            "SELECT url, title, MAX(visited_at) AS visited_at, COUNT(*) AS visits "
            "FROM history GROUP BY url ORDER BY visits DESC, visited_at DESC LIMIT ?",
            (max(1, int(limit)),),
        ).fetchall()
        return [dict(r) for r in rows]

    def delete_visit(self, visit_id: int) -> None:
        with self.conn:
            self.conn.execute("DELETE FROM history WHERE id = ?", (int(visit_id),))

    def delete_visits_for_url(self, url: str) -> None:
        with self.conn:
            self.conn.execute("DELETE FROM history WHERE url = ?", (url,))

    def clear_history(self) -> None:
        with self.conn:
            self.conn.execute("DELETE FROM history")

    def history_count(self) -> int:
        row = self.conn.execute("SELECT COUNT(*) AS n FROM history").fetchone()
        return int(row["n"]) if row else 0

    # ------------------------------------------------------------------ #
    # Marcadores
    # ------------------------------------------------------------------ #
    def add_bookmark(self, url: str, title: str = "", ts: int | None = None) -> int:
        ts = int(ts if ts is not None else time.time())
        with self.conn:
            self.conn.execute(
                "INSERT INTO bookmarks(url, title, created_at) VALUES(?, ?, ?) "
                "ON CONFLICT(url) DO UPDATE SET title = excluded.title, created_at = excluded.created_at",
                (url, title or url, ts),
            )
        row = self.conn.execute("SELECT id FROM bookmarks WHERE url = ?", (url,)).fetchone()
        return int(row["id"]) if row else 0

    def remove_bookmark(self, url: str) -> None:
        with self.conn:
            self.conn.execute("DELETE FROM bookmarks WHERE url = ?", (url,))

    def is_bookmarked(self, url: str) -> bool:
        row = self.conn.execute("SELECT 1 FROM bookmarks WHERE url = ? LIMIT 1", (url,)).fetchone()
        return row is not None

    def toggle_bookmark(self, url: str, title: str = "") -> bool:
        """Añade o quita un marcador. Devuelve True si queda guardado."""
        if self.is_bookmarked(url):
            self.remove_bookmark(url)
            return False
        self.add_bookmark(url, title)
        return True

    def update_bookmark_title(self, url: str, title: str) -> None:
        if not title:
            return
        with self.conn:
            self.conn.execute("UPDATE bookmarks SET title = ? WHERE url = ?", (title, url))

    def list_bookmarks(self, query: str | None = None, limit: int = 500) -> list[dict[str, Any]]:
        if query and query.strip():
            pattern = _like_pattern(query.strip())
            rows = self.conn.execute(
                "SELECT id, url, title, created_at FROM bookmarks "
                "WHERE title LIKE ? ESCAPE '\\' OR url LIKE ? ESCAPE '\\' "
                "ORDER BY created_at DESC, id DESC LIMIT ?",
                (pattern, pattern, int(limit)),
            ).fetchall()
        else:
            rows = self.conn.execute(
                "SELECT id, url, title, created_at FROM bookmarks "
                "ORDER BY created_at DESC, id DESC LIMIT ?",
                (int(limit),),
            ).fetchall()
        return [dict(r) for r in rows]

    def bookmark_count(self) -> int:
        row = self.conn.execute("SELECT COUNT(*) AS n FROM bookmarks").fetchone()
        return int(row["n"]) if row else 0

    # ------------------------------------------------------------------ #
    # Descargas
    # ------------------------------------------------------------------ #
    def add_download(
        self,
        filename: str,
        path: str,
        url: str = "",
        total_bytes: int = 0,
        received_bytes: int = 0,
        state: str = "progress",
        ts: int | None = None,
    ) -> int:
        ts = int(ts if ts is not None else time.time())
        with self.conn:
            cur = self.conn.execute(
                "INSERT INTO downloads(filename, path, url, total_bytes, received_bytes, state, created_at) "
                "VALUES(?, ?, ?, ?, ?, ?, ?)",
                (filename, path, url, int(total_bytes), int(received_bytes), state, ts),
            )
            return int(cur.lastrowid)

    def update_download(self, download_id: int, **fields: Any) -> None:
        updates = {k: v for k, v in fields.items() if k in _DOWNLOAD_FIELDS}
        if not updates:
            return
        assignments = ", ".join(f"{key} = ?" for key in updates)
        values = list(updates.values()) + [int(download_id)]
        with self.conn:
            self.conn.execute(f"UPDATE downloads SET {assignments} WHERE id = ?", values)

    def list_downloads(self, limit: int = 100) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            "SELECT id, filename, path, url, total_bytes, received_bytes, state, created_at "
            "FROM downloads ORDER BY created_at DESC, id DESC LIMIT ?",
            (int(limit),),
        ).fetchall()
        return [dict(r) for r in rows]

    def delete_download(self, download_id: int) -> None:
        with self.conn:
            self.conn.execute("DELETE FROM downloads WHERE id = ?", (int(download_id),))

    def mark_unfinished_downloads_interrupted(self) -> None:
        with self.conn:
            self.conn.execute(
                "UPDATE downloads SET state = 'interrupted' WHERE state IN ('progress', 'paused')"
            )

    # ------------------------------------------------------------------ #
    # Apps (catálogo, apps fijadas en la página de inicio y personalizadas)
    # ------------------------------------------------------------------ #
    def sync_apps(self, catalog: list[dict[str, Any]]) -> int:
        """Añade a la tabla las apps del catálogo que falten.

        No modifica las que ya existen: así se conservan las que el usuario
        haya fijado o desfijado y las personalizadas. Devuelve cuántas añadió.
        """
        added = 0
        now = int(time.time())
        with self.conn:
            for index, app in enumerate(catalog):
                cur = self.conn.execute(
                    "INSERT OR IGNORE INTO apps"
                    "(url, name, category, color, glyph, pinned, is_custom, position, created_at) "
                    "VALUES(?, ?, ?, ?, ?, ?, 0, ?, ?)",
                    (
                        app["url"],
                        app["name"],
                        app.get("category", ""),
                        app.get("color", "#3566F0"),
                        app.get("glyph", "?"),
                        1 if app.get("default") else 0,
                        index,
                        now,
                    ),
                )
                added += max(0, cur.rowcount)
        return added

    def list_apps(
        self,
        query: str | None = None,
        category: str | None = None,
        only_pinned: bool = False,
    ) -> list[dict[str, Any]]:
        clauses: list[str] = []
        params: list[Any] = []
        if only_pinned:
            clauses.append("pinned = 1")
        if category:
            clauses.append("category = ?")
            params.append(category)
        if query and query.strip():
            pattern = _like_pattern(query.strip())
            clauses.append("(name LIKE ? ESCAPE '\\' OR url LIKE ? ESCAPE '\\' OR category LIKE ? ESCAPE '\\')")
            params.extend([pattern, pattern, pattern])
        where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
        if only_pinned:
            order = " ORDER BY position ASC, created_at ASC, name COLLATE NOCASE ASC"
        else:
            order = " ORDER BY pinned DESC, position ASC, name COLLATE NOCASE ASC"
        rows = self.conn.execute(
            "SELECT url, name, category, color, glyph, pinned, is_custom, position, created_at "
            f"FROM apps{where}{order}",
            params,
        ).fetchall()
        return [dict(r) for r in rows]

    def pinned_apps(self) -> list[dict[str, Any]]:
        return self.list_apps(only_pinned=True)

    def app_categories(self) -> list[str]:
        """Categorías presentes en la tabla, en orden de aparición del catálogo."""
        rows = self.conn.execute(
            "SELECT category FROM apps GROUP BY category ORDER BY MIN(position) ASC"
        ).fetchall()
        return [r["category"] for r in rows if r["category"]]

    def get_app(self, url: str) -> dict[str, Any] | None:
        row = self.conn.execute(
            "SELECT url, name, category, color, glyph, pinned, is_custom, position, created_at "
            "FROM apps WHERE url = ?",
            (url,),
        ).fetchone()
        return dict(row) if row is not None else None

    def set_app_pinned(self, url: str, pinned: bool) -> None:
        with self.conn:
            self.conn.execute("UPDATE apps SET pinned = ? WHERE url = ?", (1 if pinned else 0, url))

    def toggle_app_pinned(self, url: str) -> bool | None:
        """Invierte si una app está fijada. Devuelve el nuevo estado o None si no existe."""
        app = self.get_app(url)
        if app is None:
            return None
        new = not bool(app["pinned"])
        self.set_app_pinned(url, new)
        return new

    def add_custom_app(
        self,
        name: str,
        url: str,
        color: str,
        glyph: str,
        category: str = "Personalizada",
    ) -> bool:
        """Crea una app personalizada (fijada). Devuelve False si la URL ya existía."""
        now = int(time.time())
        existing = self.get_app(url)
        with self.conn:
            if existing is not None:
                self.conn.execute(
                    "UPDATE apps SET name = ?, color = ?, glyph = ?, pinned = 1 WHERE url = ?",
                    (name, color, glyph, url),
                )
                return False
            row = self.conn.execute("SELECT COALESCE(MAX(position), 0) AS m FROM apps").fetchone()
            position = int(row["m"]) + 1 if row else 1
            self.conn.execute(
                "INSERT INTO apps(url, name, category, color, glyph, pinned, is_custom, position, created_at) "
                "VALUES(?, ?, ?, ?, ?, 1, 1, ?, ?)",
                (url, name, category, color, glyph, position, now),
            )
        return True

    def remove_custom_app(self, url: str) -> bool:
        """Borra una app personalizada. Las del catálogo no se pueden borrar (solo desfijar)."""
        with self.conn:
            cur = self.conn.execute("DELETE FROM apps WHERE url = ? AND is_custom = 1", (url,))
        return cur.rowcount > 0

    def app_count(self, only_pinned: bool = False) -> int:
        sql = "SELECT COUNT(*) AS n FROM apps" + (" WHERE pinned = 1" if only_pinned else "")
        row = self.conn.execute(sql).fetchone()
        return int(row["n"]) if row else 0

    # ------------------------------------------------------------------ #
    # Permisos recordados por sitio ("allow" / "deny")
    # ------------------------------------------------------------------ #
    def get_site_permission(self, origin: str, permission: str) -> str | None:
        row = self.conn.execute(
            "SELECT decision FROM site_permissions WHERE origin = ? AND permission = ?",
            (origin, permission),
        ).fetchone()
        return row["decision"] if row is not None else None

    def set_site_permission(
        self, origin: str, permission: str, decision: str, ts: int | None = None
    ) -> None:
        if decision not in ("allow", "deny"):
            raise ValueError("Decisión de permiso no válida")
        ts = int(ts if ts is not None else time.time())
        with self.conn:
            self.conn.execute(
                "INSERT INTO site_permissions(origin, permission, decision, updated_at) "
                "VALUES(?, ?, ?, ?) "
                "ON CONFLICT(origin, permission) DO UPDATE SET "
                "decision = excluded.decision, updated_at = excluded.updated_at",
                (origin, permission, decision, ts),
            )

    def clear_site_permission(self, origin: str, permission: str) -> None:
        with self.conn:
            self.conn.execute(
                "DELETE FROM site_permissions WHERE origin = ? AND permission = ?",
                (origin, permission),
            )

    def clear_site_permissions(self) -> None:
        with self.conn:
            self.conn.execute("DELETE FROM site_permissions")

    def list_site_permissions(self) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            "SELECT origin, permission, decision, updated_at FROM site_permissions "
            "ORDER BY updated_at DESC, origin ASC"
        ).fetchall()
        return [dict(r) for r in rows]

    def permission_count(self) -> int:
        row = self.conn.execute("SELECT COUNT(*) AS n FROM site_permissions").fetchone()
        return int(row["n"]) if row else 0

    # ------------------------------------------------------------------ #
    # Comentarios y sugerencias (locales hasta que el usuario los envía)
    # ------------------------------------------------------------------ #
    def add_comment(self, kind: str, message: str, contact: str = "", ts: int | None = None) -> int:
        created = int(ts if ts is not None else time.time())
        with self.conn:
            cur = self.conn.execute(
                "INSERT INTO comments(kind, message, contact, created_at) VALUES(?, ?, ?, ?)",
                (str(kind or "Sugerencia"), str(message).strip(), str(contact or "").strip(), created),
            )
        return int(cur.lastrowid)

    def get_comment(self, comment_id: int) -> dict[str, Any] | None:
        row = self.conn.execute(
            "SELECT id, kind, message, contact, created_at, sent FROM comments WHERE id = ?",
            (int(comment_id),),
        ).fetchone()
        return dict(row) if row is not None else None

    def list_comments(self, limit: int = 100) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            "SELECT id, kind, message, contact, created_at, sent FROM comments "
            "ORDER BY created_at DESC, id DESC LIMIT ?",
            (int(limit),),
        ).fetchall()
        return [dict(r) for r in rows]

    def mark_comment_sent(self, comment_id: int) -> None:
        with self.conn:
            self.conn.execute("UPDATE comments SET sent = 1 WHERE id = ?", (int(comment_id),))

    def delete_comment(self, comment_id: int) -> None:
        with self.conn:
            self.conn.execute("DELETE FROM comments WHERE id = ?", (int(comment_id),))

    def clear_comments(self) -> None:
        with self.conn:
            self.conn.execute("DELETE FROM comments")

    def comment_count(self) -> int:
        row = self.conn.execute("SELECT COUNT(*) AS n FROM comments").fetchone()
        return int(row["n"]) if row else 0
