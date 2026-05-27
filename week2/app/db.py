"""SQLite persistence layer (Exercise 3 refactor).

Responsibilities:

* Resolve the database file location from :mod:`.config` so the path is
  configurable via the ``DATABASE_PATH`` env var.
* Provide a context-managed :func:`connection` helper that yields a
  ``sqlite3.Connection`` with ``Row`` factory and dict-row access.
* Expose a small typed CRUD surface returning ``dict`` rows so routers do not
  have to know about ``sqlite3.Row``.
"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterable, Iterator, Optional

from .config import get_settings


def _row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    return {key: row[key] for key in row.keys()}


def _action_item_row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    data = _row_to_dict(row)
    if "done" in data:
        data["done"] = bool(data["done"])
    return data


def _ensure_data_directory(database_path: Path) -> None:
    database_path.parent.mkdir(parents=True, exist_ok=True)


@contextmanager
def connection() -> Iterator[sqlite3.Connection]:
    """Yield a SQLite connection scoped to a single unit of work.

    Commits on clean exit, rolls back on exception, and always closes the
    underlying connection. Use this instead of ad-hoc ``sqlite3.connect`` calls
    so transaction boundaries are explicit and testable.
    """
    settings = get_settings()
    _ensure_data_directory(settings.database_path)
    conn = sqlite3.connect(settings.database_path)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    """Create tables if they do not yet exist. Safe to call repeatedly."""
    with connection() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                content TEXT NOT NULL,
                created_at TEXT DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS action_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                note_id INTEGER,
                text TEXT NOT NULL,
                done INTEGER DEFAULT 0,
                created_at TEXT DEFAULT (datetime('now')),
                FOREIGN KEY (note_id) REFERENCES notes(id)
            );
            """
        )


def insert_note(content: str) -> int:
    with connection() as conn:
        cursor = conn.execute("INSERT INTO notes (content) VALUES (?)", (content,))
        return int(cursor.lastrowid)


def list_notes() -> list[dict[str, Any]]:
    with connection() as conn:
        rows = conn.execute(
            "SELECT id, content, created_at FROM notes ORDER BY id DESC"
        ).fetchall()
        return [_row_to_dict(row) for row in rows]


def get_note(note_id: int) -> Optional[dict[str, Any]]:
    with connection() as conn:
        row = conn.execute(
            "SELECT id, content, created_at FROM notes WHERE id = ?", (note_id,)
        ).fetchone()
        return _row_to_dict(row) if row is not None else None


def insert_action_items(
    items: Iterable[str], note_id: Optional[int] = None
) -> list[int]:
    materialized = list(items)
    if not materialized:
        return []
    with connection() as conn:
        ids: list[int] = []
        for item in materialized:
            cursor = conn.execute(
                "INSERT INTO action_items (note_id, text) VALUES (?, ?)",
                (note_id, item),
            )
            ids.append(int(cursor.lastrowid))
        return ids


def list_action_items(note_id: Optional[int] = None) -> list[dict[str, Any]]:
    with connection() as conn:
        if note_id is None:
            rows = conn.execute(
                "SELECT id, note_id, text, done, created_at "
                "FROM action_items ORDER BY id DESC"
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT id, note_id, text, done, created_at "
                "FROM action_items WHERE note_id = ? ORDER BY id DESC",
                (note_id,),
            ).fetchall()
        return [_action_item_row_to_dict(row) for row in rows]


def get_action_item(action_item_id: int) -> Optional[dict[str, Any]]:
    with connection() as conn:
        row = conn.execute(
            "SELECT id, note_id, text, done, created_at "
            "FROM action_items WHERE id = ?",
            (action_item_id,),
        ).fetchone()
        return _action_item_row_to_dict(row) if row is not None else None


def mark_action_item_done(action_item_id: int, done: bool) -> bool:
    """Update the ``done`` flag. Returns True if a row was updated."""
    with connection() as conn:
        cursor = conn.execute(
            "UPDATE action_items SET done = ? WHERE id = ?",
            (1 if done else 0, action_item_id),
        )
        return cursor.rowcount > 0
