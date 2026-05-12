"""
next_refresh.py — compute the next scheduled refresh datetime from a
Power BI refresh schedule (days[], times[], timezone string).

The Power BI schedule API returns:
  days:  ["Sunday", "Monday", ...]
  times: ["07:00", "12:00", ...]
  localTimeZoneId: "Eastern Standard Time" (Windows TZ name)

zoneinfo uses IANA names; tzdata maps Windows → IANA on all platforms.
"""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

# Windows TZ name → IANA TZ name for the most common US/org timezones.
# zoneinfo + tzdata handles most IANA names directly, but Power BI returns
# Windows names, so we translate them here.
_WINDOWS_TO_IANA: dict[str, str] = {
    "Eastern Standard Time": "America/New_York",
    "Central Standard Time": "America/Chicago",
    "Mountain Standard Time": "America/Denver",
    "Pacific Standard Time": "America/Los_Angeles",
    "US Eastern Standard Time": "America/Indiana/Indianapolis",
    "UTC": "UTC",
    "GMT Standard Time": "Europe/London",
    "Romance Standard Time": "Europe/Paris",
    "Central Europe Standard Time": "Europe/Budapest",
    "China Standard Time": "Asia/Shanghai",
    "India Standard Time": "Asia/Kolkata",
    "AUS Eastern Standard Time": "Australia/Sydney",
}

_DAY_MAP: dict[str, int] = {
    "Sunday": 6,
    "Monday": 0,
    "Tuesday": 1,
    "Wednesday": 2,
    "Thursday": 3,
    "Friday": 4,
    "Saturday": 5,
}


def compute_next_refresh(
    days: list[str] | None,
    times: list[str] | None,
    timezone_id: str | None,
) -> str | None:
    """
    Return the next scheduled refresh as a UTC ISO-8601 string, or None if the
    schedule is empty / cannot be parsed.

    Args:
        days:         e.g. ["Monday", "Wednesday", "Friday"]
        times:        e.g. ["07:00", "14:00"]
        timezone_id:  Windows or IANA timezone name from Power BI schedule API
    """
    if not days or not times or not timezone_id:
        return None

    # Resolve timezone
    iana_name = _WINDOWS_TO_IANA.get(timezone_id, timezone_id)
    try:
        tz = ZoneInfo(iana_name)
    except (ZoneInfoNotFoundError, KeyError):
        return None

    now = datetime.now(tz=tz)
    candidates: list[datetime] = []

    for day_name in days:
        target_weekday = _DAY_MAP.get(day_name)
        if target_weekday is None:
            continue
        days_ahead = (target_weekday - now.weekday()) % 7

        for time_str in times:
            try:
                hour, minute = (int(p) for p in time_str.split(":"))
            except ValueError:
                continue

            candidate = now.replace(
                hour=hour, minute=minute, second=0, microsecond=0
            ) + timedelta(days=days_ahead)

            # If it falls at the same weekday/time but already passed today,
            # push it one week forward.
            if candidate <= now:
                candidate += timedelta(weeks=1)

            candidates.append(candidate)

    if not candidates:
        return None

    next_dt = min(candidates)
    # Return as UTC ISO string for consistent front-end formatting
    return next_dt.astimezone(ZoneInfo("UTC")).isoformat()
