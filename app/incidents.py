"""Deterministic grouping of related complaints into incidents."""
from collections import defaultdict
from datetime import datetime
from .similarity import complaint_similarity

def _date(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))

def detect_incidents(complaints: list[dict], minimum_members: int = 2) -> list[dict]:
    if not complaints: return []
    parent = list(range(len(complaints)))
    def find(index: int) -> int:
        while parent[index] != index:
            parent[index] = parent[parent[index]]; index = parent[index]
        return index
    def union(left: int, right: int) -> None:
        a, b = find(left), find(right)
        if a != b: parent[b] = a
    for left in range(len(complaints)):
        for right in range(left + 1, len(complaints)):
            one, two = complaints[left], complaints[right]
            if one.get("category") != two.get("category") or one.get("city", "") != two.get("city", ""): continue
            try: days = abs((_date(one["created_at"]) - _date(two["created_at"])).days)
            except (KeyError, ValueError): days = 999
            if days > 45: continue
            one_location = (one.get("extracted_location") or one.get("location", "")).strip().lower()
            two_location = (two.get("extracted_location") or two.get("location", "")).strip().lower()
            place_match = one.get("place_type", "") == two.get("place_type", "")
            location_match = one_location == two_location
            similarity = complaint_similarity(one, two)
            if (location_match and place_match and similarity >= .24) or similarity >= .58: union(left, right)
    groups = defaultdict(list)
    for index in range(len(complaints)): groups[find(index)].append(complaints[index])
    incidents = []
    for members in groups.values():
        if len(members) < minimum_members: continue
        members.sort(key=lambda item: item.get("created_at", ""))
        category, city = members[0].get("category", "Other"), members[0].get("city", "Not specified")
        location_counts = defaultdict(int)
        for item in members: location_counts[(item.get("extracted_location") or item.get("location") or "Not specified")] += 1
        location = max(location_counts.items(), key=lambda pair: pair[1])[0]
        place_counts = defaultdict(int)
        for item in members: place_counts[item.get("place_type", "Public Area")] += 1
        place_type = max(place_counts.items(), key=lambda pair: pair[1])[0]
        levels = {"LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}
        priority = max((item.get("priority", "LOW") for item in members), key=lambda value: levels.get(value, 0))
        incidents.append({"incident_id": f"INC-{len(incidents) + 1:03d}", "title": f"{category} problem — {location}", "category": category, "city": city, "place_type": place_type, "location": location, "complaint_count": len(members), "priority": priority, "trend": "Rising" if len(members) >= 4 else "Stable", "status": "Active", "first_reported": members[0].get("created_at", "")[:10], "latest_report": members[-1].get("created_at", "")[:10], "complaint_ids": [item["complaint_id"] for item in members]})
    return sorted(incidents, key=lambda item: (-item["complaint_count"], item["incident_id"]))
