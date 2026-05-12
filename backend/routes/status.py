"""
status.py — GET /api/pbi/status

Returns the cached Power BI dataset list enriched with a computed
nextRefresh value (always relative to the current moment).
Called by the Teams Tab (every 60 s via setInterval) and by the
Outgoing Webhook handler before building the Adaptive Card.
"""

from flask import Blueprint, jsonify
from utils.data_store import get_items, get_last_updated
from utils.next_refresh import compute_next_refresh

status_bp = Blueprint("status", __name__)


@status_bp.route("/api/pbi/status", methods=["GET"])
def get_status():
    items = get_items()
    enriched = []

    for item in items:
        enriched_item = dict(item)
        # Compute next refresh at query-time so it's always relative to now
        enriched_item["nextRefresh"] = compute_next_refresh(
            days=item.get("scheduleDays"),
            times=item.get("scheduleTimes"),
            timezone_id=item.get("scheduleTimezone"),
        )
        enriched.append(enriched_item)

    return jsonify(
        {
            "items": enriched,
            "lastUpdated": get_last_updated(),
        }
    )
