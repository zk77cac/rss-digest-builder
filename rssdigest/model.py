from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib


@dataclass(slots=True)
class FeedItem:
    title: str
    link: str
    source: str
    published: datetime
    summary: str = ''

    @property
    def item_id(self) -> str:
        raw = f'{self.source}\n{self.link}\n{self.title}'.encode('utf-8')
        return hashlib.sha256(raw).hexdigest()[:24]

    def age_hours(self, now: datetime | None = None) -> float:
        current = now or datetime.now(timezone.utc)
        return (current - self.published).total_seconds() / 3600
