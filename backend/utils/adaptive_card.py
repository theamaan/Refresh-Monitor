"""
adaptive_card.py — build an Adaptive Card payload that mimics the
Power BI "Refresh Monitor" table layout from the screenshot:

  Name | Type | Last Refresh | Next Refresh | Status
"""

from __future__ import annotations


# Status → colour in Adaptive Card Attention/Good/Warning/Accent colours
_STATUS_COLOUR: dict[str, str] = {
    "Completed": "Good",
    "Failed": "Attention",
    "Unknown": "Warning",       # in-progress / unknown
    "Disabled": "Accent",
}

_COLUMN_WIDTHS = ["stretch", "auto", "auto", "auto", "auto"]
_HEADERS = ["Name", "Type", "Last Refresh", "Next Refresh", "Status"]


def _header_row() -> dict:
    return {
        "type": "ColumnSet",
        "columns": [
            {
                "type": "Column",
                "width": w,
                "items": [
                    {
                        "type": "TextBlock",
                        "text": h,
                        "weight": "Bolder",
                        "size": "Small",
                        "color": "Accent",
                        "wrap": False,
                    }
                ],
            }
            for h, w in zip(_HEADERS, _COLUMN_WIDTHS)
        ],
    }


def _separator() -> dict:
    return {"type": "TextBlock", "text": "", "separator": True, "spacing": "None"}


def _format_dt(iso_str: str | None) -> str:
    """Return a human-readable datetime string from an ISO-8601 UTC string."""
    if not iso_str:
        return "—"
    try:
        from datetime import datetime, timezone

        dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
        # Display in local-ish format without timezone noise
        return dt.astimezone(timezone.utc).strftime("%-m/%-d/%Y, %-I:%M %p UTC")
    except Exception:
        return iso_str


def _data_row(item: dict) -> dict:
    name = item.get("name", "Unknown")
    item_type = item.get("type", "—")
    last_refresh = _format_dt(item.get("lastRefreshEnd") or item.get("lastRefreshStart"))
    next_refresh = _format_dt(item.get("nextRefresh"))
    status = item.get("status") or "—"
    status_colour = _STATUS_COLOUR.get(status, "Default")

    cells = [
        {"text": name, "wrap": True},
        {"text": item_type, "wrap": False},
        {"text": last_refresh, "wrap": False},
        {"text": next_refresh, "wrap": False},
        {"text": status, "color": status_colour, "weight": "Bolder", "wrap": False},
    ]

    return {
        "type": "ColumnSet",
        "columns": [
            {
                "type": "Column",
                "width": w,
                "items": [{"type": "TextBlock", "text": c["text"], **{k: v for k, v in c.items() if k != "text"}, "size": "Small"}],
            }
            for c, w in zip(cells, _COLUMN_WIDTHS)
        ],
    }


def build_refresh_card(items: list[dict], last_updated: str | None = None) -> dict:
    """
    Return a Teams Adaptive Card (as a Python dict) listing all Power BI
    datasets/reports with their refresh status.

    The dict is serialised to JSON by Flask's jsonify before being sent to Teams.
    """
    body: list[dict] = [
        {
            "type": "TextBlock",
            "text": "Power BI Refresh Status",
            "weight": "Bolder",
            "size": "Medium",
        }
    ]

    if last_updated:
        body.append(
            {
                "type": "TextBlock",
                "text": f"Last synced: {_format_dt(last_updated)}",
                "size": "Small",
                "isSubtle": True,
                "spacing": "None",
            }
        )

    body.append(_separator())
    body.append(_header_row())

    if not items:
        body.append(
            {
                "type": "TextBlock",
                "text": "No data yet — Power Automate has not pushed any data. Run the flow manually to populate.",
                "isSubtle": True,
                "wrap": True,
            }
        )
    else:
        for item in items:
            body.append(_data_row(item))

    card = {
        "type": "AdaptiveCard",
        "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
        "version": "1.4",
        "body": body,
    }

    return {
        "type": "message",
        "attachments": [
            {
                "contentType": "application/vnd.microsoft.card.adaptive",
                "contentUrl": None,
                "content": card,
            }
        ],
    }
