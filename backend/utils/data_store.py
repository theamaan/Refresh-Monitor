"""
data_store.py — in-memory cache for Power BI refresh data.

Power Automate POSTs fresh data here via /api/pbi/cache every 30 min.
The Tab and Outgoing Webhook both read from here.
"""

from datetime import datetime, timezone
from threading import Lock

_lock = Lock()
_items: list = []
_last_updated: str | None = None


def set_items(items: list) -> None:
    """Replace the cached dataset list and record the update time (UTC ISO)."""
    global _items, _last_updated
    with _lock:
        _items = items
        _last_updated = datetime.now(timezone.utc).isoformat()


def get_items() -> list:
    """Return a shallow copy of the cached dataset list."""
    with _lock:
        return list(_items)


def get_last_updated() -> str | None:
    """Return ISO timestamp of the last successful cache update, or None."""
    with _lock:
        return _last_updated
