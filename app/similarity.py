"""Similarity algorithms implemented without machine learning."""
from typing import Dict, Iterable, List

from .text_processor import meaningful_tokens


def jaccard_similarity(first: Iterable[str], second: Iterable[str]) -> float:
    left, right = set(first), set(second)
    if not left and not right:
        return 1.0
    if not left or not right:
        return 0.0
    return len(left & right) / len(left | right)


def complaint_similarity(new: dict, old: dict) -> float:
    text_score = jaccard_similarity(new.get("tokens") or meaningful_tokens(new.get("description", "")), old.get("tokens") or meaningful_tokens(old.get("description", "")))
    category_score = 1.0 if new.get("category") and new.get("category") == old.get("category") else 0.0
    new_location, old_location = (new.get("location") or "").strip().lower(), (old.get("location") or "").strip().lower()
    location_score = 1.0 if new_location and new_location != "not specified" and new_location == old_location else 0.0
    common_keywords = len((set(new.get("tokens", [])) & set(old.get("tokens", []))))
    score = (text_score * 0.60) + (category_score * 0.25) + (location_score * 0.15)
    if common_keywords >= 3:
        score += 0.05
    return min(1.0, round(score, 4))


def top_similar(new: dict, previous: List[dict], limit: int = 5, minimum: float = 0.12) -> List[dict]:
    matches = []
    for old in previous:
        score = complaint_similarity(new, old)
        if score >= minimum:
            matches.append({"complaint_id": old.get("complaint_id"), "similarity": round(score * 100, 1), "description": old.get("description", "")[:120], "location": old.get("location", "Not specified"), "date": old.get("created_at", "")[:10]})
    return sorted(matches, key=lambda item: (-item["similarity"], item["complaint_id"] or ""))[:limit]
