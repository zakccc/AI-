"""缓存：优先 Redis，不可用时回退内存字典。"""

from __future__ import annotations

import hashlib
import json
import threading
import time
from typing import Any

from app.config import Settings

try:
    import redis
except ImportError:  # pragma: no cover
    redis = None  # type: ignore


class CacheService:
    """简历解析/评分结果缓存。"""

    def __init__(self, settings: Settings) -> None:
        self.ttl = settings.cache_ttl_seconds
        self.backend = "memory"
        self._mem: dict[str, tuple[float, str]] = {}
        self._lock = threading.Lock()
        self._redis = None

        if settings.redis_url and redis is not None:
            try:
                client = redis.from_url(settings.redis_url, decode_responses=True)
                client.ping()
                self._redis = client
                self.backend = "redis"
            except Exception:
                self._redis = None
                self.backend = "memory"

    @staticmethod
    def make_key(file_bytes: bytes, job_description: str) -> str:
        h = hashlib.sha256()
        h.update(file_bytes)
        h.update(b"::")
        h.update(job_description.strip().encode("utf-8"))
        return "resume:analyze:" + h.hexdigest()

    def get(self, key: str) -> dict[str, Any] | None:
        if self._redis is not None:
            raw = self._redis.get(key)
            if raw:
                return json.loads(raw)
            return None

        with self._lock:
            item = self._mem.get(key)
            if not item:
                return None
            expire_at, payload = item
            if time.time() > expire_at:
                self._mem.pop(key, None)
                return None
            return json.loads(payload)

    def set(self, key: str, value: dict[str, Any]) -> None:
        payload = json.dumps(value, ensure_ascii=False)
        if self._redis is not None:
            self._redis.setex(key, self.ttl, payload)
            return
        with self._lock:
            self._mem[key] = (time.time() + self.ttl, payload)
