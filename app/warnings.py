"""Statistics-based early warning generation."""
from collections import Counter
from datetime import date, datetime, timedelta
from .utils import percent_change, utc_now_iso

def generate_warnings(complaints: list[dict], lookback_days: int = 28) -> list[dict]:
    today = date.today(); current_start = today - timedelta(days=6); baseline_start = today - timedelta(days=lookback_days)
    current, baseline = Counter(), Counter()
    for item in complaints:
        try: day = datetime.fromisoformat(item["created_at"].replace("Z", "+00:00")).date()
        except (KeyError, ValueError): continue
        key = (item.get("category", "Other"), item.get("city", "Not specified"), item.get("extracted_location") or item.get("location") or "Not specified")
        if day >= current_start: current[key] += 1
        elif day >= baseline_start: baseline[key] += 1
    result = []
    for (issue, city, location), current_count in current.items():
        average = baseline[(issue, city, location)] / 3.0; growth = percent_change(average, current_count)
        if current_count >= 3 and (growth >= 50 or current_count >= average * 2):
            risk = "CRITICAL" if current_count >= 8 or growth >= 300 else "HIGH" if current_count >= 5 or growth >= 150 else "MEDIUM"
            result.append({"warning_type": "activity_surge", "issue": issue, "city": city, "location": location, "normal_average": round(average, 1), "current_count": current_count, "growth_percent": growth, "risk": risk, "reason": "Complaint activity is significantly above the recent baseline.", "created_at": utc_now_iso()})
    return sorted(result, key=lambda item: (-item["growth_percent"], item["issue"], item["city"], item["location"]))
