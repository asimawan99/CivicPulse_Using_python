"""Rule-based severity scoring."""
from typing import List

from .config import SAFETY_WORDS
from .text_processor import tokenize

LEVELS = ("LOW", "MEDIUM", "HIGH", "CRITICAL")

def assess_severity(description: str, category: str, affected_people: int, duration_days: int) -> dict:
    tokens = set(tokenize(description))
    score = 0
    reasons: List[str] = []
    safety_hits = sorted(tokens & SAFETY_WORDS)
    if safety_hits:
        score += min(25, 8 + len(safety_hits) * 4)
        reasons.append("Safety-related signals detected: " + ", ".join(safety_hits))
    if affected_people >= 100:
        score += 25; reasons.append("A large population is affected")
    elif affected_people >= 25:
        score += 18; reasons.append("Multiple people are affected")
    elif affected_people >= 5:
        score += 10; reasons.append("More than one person is affected")
    if duration_days >= 14:
        score += 18; reasons.append("The problem has continued for at least two weeks")
    elif duration_days >= 7:
        score += 12; reasons.append("The problem has continued for multiple days")
    elif duration_days >= 2:
        score += 6; reasons.append("The problem has lasted more than one day")
    if category in {"Electricity", "Security", "Healthcare", "Environment"}:
        score += 8; reasons.append(f"{category} issues can create elevated operational or safety impact")
    if category in {"Water", "Roads & Infrastructure", "Sanitation"} and (tokens & {"flooded", "collapse", "burst", "sewage", "manhole"}):
        score += 10; reasons.append("Infrastructure or public-health damage signal detected")
    level = "CRITICAL" if score >= 45 else "HIGH" if score >= 28 else "MEDIUM" if score >= 12 else "LOW"
    return {"level": level, "score": min(score, 100), "reasons": reasons or ["No elevated severity indicators were detected"]}
