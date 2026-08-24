"""Transparent operational priority scoring."""
from typing import List

from .config import PUBLIC_LOCATION_WORDS, SAFETY_WORDS, URGENCY_WORDS
from .text_processor import tokenize

LEVELS = ("LOW", "MEDIUM", "HIGH", "CRITICAL")

def calculate_priority(description: str, category: str, location: str, affected_people: int, duration_days: int, severity: dict, urgency: str) -> dict:
    tokens = set(tokenize(description + " " + location.lower()))
    score = 0
    reasons: List[str] = []
    if tokens & SAFETY_WORDS:
        score += 25; reasons.append("Safety risk is present")
    if affected_people >= 100:
        score += 25; reasons.append("A large number of people are affected")
    elif affected_people >= 25:
        score += 18; reasons.append("Multiple people are affected")
    elif affected_people >= 5:
        score += 8; reasons.append("Several people are affected")
    if tokens & PUBLIC_LOCATION_WORDS:
        score += 12; reasons.append("Public infrastructure or a shared facility is affected")
    if duration_days >= 14:
        score += 15; reasons.append("Complaint has continued for multiple weeks")
    elif duration_days >= 3:
        score += 9; reasons.append("Complaint has continued for multiple days")
    urgency_points = {"IMMEDIATE": 25, "HIGH": 15, "MEDIUM": 7, "LOW": 0}
    if urgency_points.get(urgency, 0):
        score += urgency_points[urgency]; reasons.append(f"Urgency is {urgency.lower()}")
    if severity.get("level") == "CRITICAL":
        score += 15; reasons.append("Severity assessment is critical")
    elif severity.get("level") == "HIGH":
        score += 8; reasons.append("Severity assessment is high")
    if category in {"Healthcare", "Security", "Electricity"}:
        score += 5; reasons.append(f"{category} requires prompt operational review")
    level = "CRITICAL" if score >= 55 else "HIGH" if score >= 32 else "MEDIUM" if score >= 15 else "LOW"
    return {"level": level, "score": min(score, 100), "reasons": reasons or ["No high-impact priority factors were detected"]}


def detect_urgency(description: str, category: str, severity: dict) -> dict:
    tokens = set(tokenize(description))
    hits = sorted(tokens & URGENCY_WORDS)
    reasons: List[str] = []
    score = len(hits) * 20
    if hits:
        reasons.append("Urgency signals detected: " + ", ".join(hits))
    if category in {"Healthcare", "Security"} and tokens & {"injury", "injured", "ambulance", "intruder", "violence", "threat"}:
        score += 25; reasons.append("Category-specific safety signal detected")
    if category == "Electricity" and tokens & {"shock", "fire", "fallen", "spark"}:
        score += 25; reasons.append("Electrical hazard signal detected")
    if tokens & {"gas", "chemical", "collapse"}:
        score += 30; reasons.append("Potential immediate hazard detected")
    if severity.get("level") == "CRITICAL":
        score += 15; reasons.append("Severity is critical")
    level = "IMMEDIATE" if score >= 50 else "HIGH" if score >= 25 else "MEDIUM" if score >= 10 else "LOW"
    return {"level": level, "score": min(score, 100), "reasons": reasons or ["No immediate danger signals were detected"], "disclaimer": "CivicPulse prioritization is informational and is not an emergency service. Contact local emergency services for immediate danger."}
