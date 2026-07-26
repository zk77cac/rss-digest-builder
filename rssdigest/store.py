from __future__ import annotations

from pathlib import Path
import sqlite3

from .model import FeedItem

SCHEMA = '''
CREATE TABLE IF NOT EXISTS items (
    item_id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    link TEXT NOT NULL,
    source TEXT NOT NULL,
    published TEXT NOT NULL,
    summary TEXT NOT NULL DEFAULT ''
);
'''


class DigestStore:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(self.path)
        self.conn.execute(SCHEMA)
        self.conn.commit()

    def add_items(self, items: list[FeedItem]) -> list[FeedItem]:
        fresh: list[FeedItem] = []
        for item in items:
            cursor = self.conn.execute(
                'INSERT OR IGNORE INTO items '
                '(item_id, title, link, source, published, summary) '
                'VALUES (?, ?, ?, ?, ?, ?)',
                (
                    item.item_id,
                    item.title,
                    item.link,
                    item.source,
                    item.published.isoformat(),
                    item.summary,
                ),
            )
            if cursor.rowcount == 1:
                fresh.append(item)
        self.conn.commit()
        return fresh

    def count(self) -> int:
        row = self.conn.execute('SELECT COUNT(*) FROM items').fetchone()
        return int(row[0])

    def close(self) -> None:
        self.conn.close()

    def __enter__(self) -> 'DigestStore':
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()
