"""The end-to-end explainable complaint analysis pipeline."""
from typing import Dict

from .config import CATEGORY_RULES, CATEGORIES, DEPARTMENT_MAP
from .priority import calculate_priority, detect_urgency
from .severity import assess_severity
from .text_processor import extract_information, find_signals, normalize_text


def detect_category(description: str) -> dict:
    signals = find_signals(description, CATEGORY_RULES)
    scored = []
    for category in CATEGORIES:
        found = signals.get(category, [])
        phrase_score = sum(item["weight"] for item in found if item["kind"] == "phrase")
        keyword_score = sum(item["weight"] for item in found if item["kind"] == "keyword")
        total = phrase_score + keyword_score
        scored.append((total, len(found), category, found))
    scored.sort(key=lambda row: (-row[0], -row[1], CATEGORIES.index(row[2])))
    score, _, category, found = scored[0]
    if score == 0:
        category = "Other"
    max_reference = max(1, sum(CATEGORY_RULES.get(category, {}).get("keywords", {}).values()) // 3)
    normalized_score = min(100, round((score / max_reference) * 100)) if score else 0
    label = "High" if normalized_score >= 70 else "Medium" if normalized_score >= 35 else "Low"
    return {"category": category, "score": score, "match_score": normalized_score, "match_label": label, "matched_signals": [item["signal"] for item in found], "all_signals": signals}


def summarize(description: str, category: str, location: str, affected: int) -> str:
    clean = " ".join((description or "").strip().split())
    if len(clean) > 170:
        clean = clean[:167].rstrip() + "..."
    context = f" in {location}" if location and location != "Not specified" else ""
    people = f" affecting {affected} people" if affected else ""
    return f"{category} issue{context}{people}: {clean}"


def analyze_complaint(name: str, email: str, location: str, description: str, affected_people: int = 0) -> dict:
    category_result = detect_category(description)
    extracted = extract_information(description, location, affected_people)
    severity = assess_severity(description, category_result["category"], extracted["affected_people"], extracted["duration_days"])
    urgency = detect_urgency(description, category_result["category"], severity)
    priority = calculate_priority(description, category_result["category"], extracted["location"], extracted["affected_people"], extracted["duration_days"], severity, urgency["level"])
    return {
        "category": category_result["category"],
        "match_score": category_result["match_score"],
        "match_label": category_result["match_label"],
        "matched_signals": category_result["matched_signals"],
        "severity": severity,
        "priority": priority,
        "urgency": urgency,
        "department": DEPARTMENT_MAP.get(category_result["category"], "General Services"),
        "extracted": extracted,
        "summary": summarize(description, category_result["category"], extracted["location"], extracted["affected_people"]),
        "priority_explanation": "; ".join(priority["reasons"]),
        "normalized_text": normalize_text(description),
    }
