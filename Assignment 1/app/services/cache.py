"""
Minimal in-memory TTL cache.

This intentionally is NOT a database - it exists purely so a caller can upload
a spec once and reference it by spec_id across multiple /generate calls without
resending the full JSON every time. Data is lost on process restart and expires
after `cache_ttl_minutes` (see app/config.py).
"""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from threading import Lock

from app.config import settings


@dataclass
class _CacheEntry:
    data: dict
    expires_at: float


class TTLCache:
    def __init__(self, ttl_minutes: int | None = None):
        self._ttl_seconds = (ttl_minutes or settings.cache_ttl_minutes) * 60
        self._store: dict[str, _CacheEntry] = {}
        self._lock = Lock()

    def put(self, data: dict) -> str:
        self._evict_expired()
        key = str(uuid.uuid4())
        with self._lock:
            self._store[key] = _CacheEntry(data=data, expires_at=time.time() + self._ttl_seconds)
        return key

    def get(self, key: str) -> dict | None:
        self._evict_expired()
        entry = self._store.get(key)
        if entry is None:
            return None
        if entry.expires_at < time.time():
            with self._lock:
                self._store.pop(key, None)
            return None
        return entry.data

    def _evict_expired(self) -> None:
        now = time.time()
        with self._lock:
            expired = [k for k, v in self._store.items() if v.expires_at < now]
            for k in expired:
                self._store.pop(k, None)


# Single shared instance used across the app
spec_cache = TTLCache()
