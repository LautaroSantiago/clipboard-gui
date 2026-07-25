"""
storage.py
Persistencia del historial en SQLite. Sin dependencia de GTK.
"""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

import config

_SCHEMA = """
CREATE TABLE IF NOT EXISTS items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    category TEXT NOT NULL,
    language TEXT,
    content TEXT,
    image_path TEXT,
    preview TEXT NOT NULL,
    char_count INTEGER NOT NULL DEFAULT 0,
    pinned INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_items_category ON items(category);
CREATE INDEX IF NOT EXISTS idx_items_language ON items(language);
CREATE INDEX IF NOT EXISTS idx_items_timestamp ON items(timestamp);
"""

PREVIEW_LEN = 240


@contextmanager
def _connect():
    config.ensure_dirs()
    conn = sqlite3.connect(str(config.DB_PATH))
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with _connect() as conn:
        conn.executescript(_SCHEMA)


def _make_preview(content: str | None, category: str) -> str:
    if category == 'imagen':
        return 'Imagen'
    if not content:
        return ''
    flat = ' '.join(content.split())
    return flat[:PREVIEW_LEN]


def add_item(category: str, language: str | None = None, content: str | None = None,
             image_path: str | None = None) -> int:
    preview = _make_preview(content, category)
    char_count = len(content) if content else 0
    timestamp = datetime.now(timezone.utc).isoformat()
    with _connect() as conn:
        cur = conn.execute(
            'INSERT INTO items (timestamp, category, language, content, image_path, '
            'preview, char_count, pinned) VALUES (?, ?, ?, ?, ?, ?, ?, 0)',
            (timestamp, category, language, content, image_path, preview, char_count),
        )
        return cur.lastrowid


def get_last_item() -> sqlite3.Row | None:
    with _connect() as conn:
        cur = conn.execute('SELECT * FROM items ORDER BY id DESC LIMIT 1')
        return cur.fetchone()


def get_items(category: str | None = None, language: str | None = None,
              search: str | None = None, limit: int = 500) -> list[sqlite3.Row]:
    query = 'SELECT * FROM items WHERE 1=1'
    params: list = []
    if category and category != 'todo':
        query += ' AND category = ?'
        params.append(category)
    if language and language != 'todos':
        query += ' AND language = ?'
        params.append(language)
    if search:
        query += ' AND preview LIKE ?'
        params.append(f'%{search}%')
    query += ' ORDER BY pinned DESC, id DESC LIMIT ?'
    params.append(limit)
    with _connect() as conn:
        return conn.execute(query, params).fetchall()


def get_item(item_id: int) -> sqlite3.Row | None:
    with _connect() as conn:
        cur = conn.execute('SELECT * FROM items WHERE id = ?', (item_id,))
        return cur.fetchone()


def delete_item(item_id: int) -> str | None:
    """Borra el item y devuelve su image_path (si tenía) para limpiar el
    archivo en disco desde quien llame."""
    with _connect() as conn:
        row = conn.execute('SELECT image_path FROM items WHERE id = ?', (item_id,)).fetchone()
        conn.execute('DELETE FROM items WHERE id = ?', (item_id,))
        return row['image_path'] if row else None


def toggle_pin(item_id: int) -> None:
    with _connect() as conn:
        conn.execute('UPDATE items SET pinned = 1 - pinned WHERE id = ?', (item_id,))


def clear_all(keep_pinned: bool = True) -> list[str]:
    """Borra el historial y devuelve la lista de image_path a limpiar del disco."""
    with _connect() as conn:
        query = 'SELECT image_path FROM items WHERE image_path IS NOT NULL'
        if keep_pinned:
            query += ' AND pinned = 0'
        paths = [r['image_path'] for r in conn.execute(query).fetchall()]
        delete_query = 'DELETE FROM items'
        if keep_pinned:
            delete_query += ' WHERE pinned = 0'
        conn.execute(delete_query)
        return paths


def count_items() -> int:
    with _connect() as conn:
        return conn.execute('SELECT COUNT(*) AS c FROM items').fetchone()['c']


def prune_old(max_items: int) -> list[str]:
    """Si hay más de max_items no fijados, borra los más viejos. Devuelve
    las image_path de lo borrado para limpiar del disco."""
    with _connect() as conn:
        total = conn.execute('SELECT COUNT(*) AS c FROM items WHERE pinned = 0').fetchone()['c']
        if total <= max_items:
            return []
        to_remove = total - max_items
        rows = conn.execute(
            'SELECT id, image_path FROM items WHERE pinned = 0 '
            'ORDER BY id ASC LIMIT ?', (to_remove,)
        ).fetchall()
        ids = [r['id'] for r in rows]
        paths = [r['image_path'] for r in rows if r['image_path']]
        conn.executemany('DELETE FROM items WHERE id = ?', [(i,) for i in ids])
        return paths


def distinct_languages() -> list[str]:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT DISTINCT language FROM items WHERE category = 'codigo' "
            "AND language IS NOT NULL ORDER BY language"
        ).fetchall()
        return [r['language'] for r in rows]
