"""Tiny in-memory TTL cache for Alpaca responses."""

from __future__ import annotations

import time
from typing import Any

_STORE: dict[str, tuple[float, Any]] = {}


def get(key: str) -> Any | None:
    item = _STORE.get(key)
    if not item:
        return None
    expires, value = item
    if time.monotonic() > expires:
        _STORE.pop(key, None)
        return None
    return value


def set(key: str, value: Any, ttl_seconds: float) -> None:
    _STORE[key] = (time.monotonic() + ttl_seconds, value)


def clear_prefix(prefix: str) -> None:
    dead = [k for k in _STORE if k.startswith(prefix)]
    for k in dead:
        _STORE.pop(k, None)
