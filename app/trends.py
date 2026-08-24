"""Aggregations calculated directly from stored complaint records."""
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta

from .utils import percent_change


def _parse(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def calculate_trends(complaints: list[dict], days: int = 30) -> dict:
    today = date.today()
    start = today - timedelta(days=days - 1)
    daily = Counter()
    weekly = Counter()
    monthly = Counter()
    category = Counter()
    location = Counter()
    priority = Counter()
    for complaint in complaints:
        try:
            current = _parse(complaint["created_at"]).date()
        except (KeyError, ValueError):
            continue
        category[complaint.get("category", "Other")] += 1
        location[complaint.get("extracted_location") or complaint.get("location") or "Not specified"] += 1
        priority[complaint.get("priority", "LOW")] += 1
        if current >= start:
            daily[current.isoformat()] += 1
        monday = current - timedelta(days=current.weekday())
        weekly[monday.isoformat()] += 1
        monthly[current.strftime("%Y-%m")] += 1
    daily_series = [{"label": (start + timedelta(days=i)).isoformat(), "value": daily[(start + timedelta(days=i)).isoformat()]} for i in range(days)]
    current_week_start = today - timedelta(days=today.weekday())
    previous_week_start = current_week_start - timedelta(days=7)
    current_week = sum(1 for item in complaints if _parse(item["created_at"]).date() >= current_week_start)
    previous_week = sum(1 for item in complaints if previous_week_start <= _parse(item["created_at"]).date() < current_week_start)
    return {
        "daily": daily_series,
        "weekly": [{"label": key, "value": value} for key, value in sorted(weekly.items())[-12:]],
        "monthly": [{"label": key, "value": value} for key, value in sorted(monthly.items())[-12:]],
        "category": [{"label": key, "value": value} for key, value in category.most_common()],
        "location": [{"label": key, "value": value} for key, value in location.most_common(12)],
        "priority": [{"label": key, "value": priority.get(key, 0)} for key in ("CRITICAL", "HIGH", "MEDIUM", "LOW")],
        "period_comparison": {"current_week": current_week, "previous_week": previous_week, "change_percent": percent_change(previous_week, current_week)},
    }
