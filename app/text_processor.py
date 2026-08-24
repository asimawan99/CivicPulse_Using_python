"""Explainable text normalization and information extraction."""
import re
from typing import Dict, List, Set

from .config import STOP_WORDS


def normalize_text(text: str) -> str:
    text = (text or "").lower().replace("’", "'")
    text = re.sub(r"[^a-z0-9\s'/-]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def tokenize(text: str) -> List[str]:
    return re.findall(r"[a-z0-9]+(?:[-'][a-z0-9]+)?", normalize_text(text))


def meaningful_tokens(text: str) -> Set[str]:
    return {token for token in tokenize(text) if token not in STOP_WORDS and len(token) > 1}


def find_signals(text: str, rules: Dict[str, Dict[str, Dict[str, int]]]) -> Dict[str, List[dict]]:
    normalized = normalize_text(text)
    tokens = set(tokenize(normalized))
    signals: Dict[str, List[dict]] = {}
    for category, rule in rules.items():
        found = []
        for phrase, weight in rule.get("phrases", {}).items():
            if phrase in normalized:
                found.append({"signal": phrase, "weight": weight, "kind": "phrase"})
        for keyword, weight in rule.get("keywords", {}).items():
            if keyword in tokens:
                found.append({"signal": keyword, "weight": weight, "kind": "keyword"})
        if found:
            signals[category] = found
    return signals


def extract_information(description: str, supplied_location: str = "", supplied_affected: int = 0) -> dict:
    normalized = normalize_text(description)
    location = supplied_location.strip() or "Not specified"
    location_patterns = [
        r"\b(block\s+[A-Za-z0-9-]+|sector\s+[A-Za-z0-9-]+|zone\s+[A-Za-z0-9-]+|building\s+[A-Za-z0-9-]+)\b",
        r"\b(?:near|outside|inside|at|in|from|beside|behind)\s+([A-Z][A-Za-z0-9]*(?:\s+[A-Z][A-Za-z0-9]*){0,3})",
    ]
    for pattern in location_patterns:
        match = re.search(pattern, description, re.IGNORECASE)
        if match:
            candidate = re.sub(r"\s+", " ", match.group(1)).strip(" .,")
            if candidate and candidate.lower() not in {"the", "a", "an"}:
                location = candidate.title()
                break

    duration_days = 0
    duration_text = "Not stated"
    duration_patterns = [
        (r"(?:for|since|from)\s+(\d+)\s+days?", lambda n: n),
        (r"(?:for|since|from)\s+(\d+)\s+weeks?", lambda n: n * 7),
        (r"(?:for|since|from)\s+(\d+)\s+months?", lambda n: n * 30),
    ]
    for pattern, converter in duration_patterns:
        match = re.search(pattern, normalized)
        if match:
            duration_days = converter(int(match.group(1)))
            duration_text = f"{duration_days} day{'s' if duration_days != 1 else ''}"
            break
    if duration_days == 0 and re.search(r"since yesterday|from yesterday|yesterday", normalized):
        duration_days, duration_text = 1, "1 day"
    elif duration_days == 0 and re.search(r"since last week|last week", normalized):
        duration_days, duration_text = 7, "7 days"
    elif duration_days == 0 and re.search(r"today|just now", normalized):
        duration_text = "Less than 1 day"

    numbers = re.findall(r"\b(\d{1,7})\s+(?:people|persons|residents|students|families|users|staff|patients)\b", normalized)
    affected = int(numbers[0]) if numbers else max(0, int(supplied_affected or 0))
    issue_tokens = [token for token in meaningful_tokens(description) if token not in {"since", "yesterday", "today", "days", "week", "people"}]
    return {
        "location": location,
        "duration_days": duration_days,
        "duration_text": duration_text,
        "affected_people": affected,
        "issue_type": " ".join(issue_tokens[:6]) if issue_tokens else "general complaint",
        "time_references": [word for word in ("today", "yesterday", "week", "month", "morning", "evening", "night") if word in normalized],
        "tokens": sorted(meaningful_tokens(description)),
    }
