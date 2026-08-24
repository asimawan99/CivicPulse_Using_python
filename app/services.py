"""Application services coordinating analysis, persistence, and reporting."""
import csv
import re
from pathlib import Path
from typing import Optional

from .analyzer import analyze_complaint
from .config import CATEGORIES, DATA_DIR, MAX_AFFECTED_PEOPLE, MAX_DESCRIPTION_LENGTH, MAX_EMAIL_LENGTH, MAX_LOCATION_LENGTH, MAX_NAME_LENGTH, PAKISTAN_CITIES, PLACE_TYPES
from .database import Database
from .incidents import detect_incidents
from .similarity import top_similar
from .trends import calculate_trends
from .utils import utc_now_iso
from .warnings import generate_warnings

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

class CivicPulseService:
    def __init__(self, database: Optional[Database] = None):
        self.db = database or Database()
        self.db.initialize()

    def validate_submission(self, name: str, email: str, location: str, description: str, affected_people: int, city: str = "Not specified", place_type: str = "Public Area") -> None:
        if not name.strip() or len(name.strip()) > MAX_NAME_LENGTH: raise ValueError("Name is required and must be 100 characters or fewer")
        if not EMAIL_RE.match(email.strip()) or len(email.strip()) > MAX_EMAIL_LENGTH: raise ValueError("A valid email address is required")
        if not location.strip() or len(location.strip()) > MAX_LOCATION_LENGTH: raise ValueError("Location is required and must be 160 characters or fewer")
        if not description.strip() or len(description.strip()) > MAX_DESCRIPTION_LENGTH: raise ValueError("Complaint description is required and must be 2,000 characters or fewer")
        if affected_people < 0 or affected_people > MAX_AFFECTED_PEOPLE: raise ValueError("Affected people must be between 0 and 1,000,000")
        if city and city != "Not specified" and city not in PAKISTAN_CITIES: raise ValueError("Please select a supported Pakistan city")
        if place_type and place_type not in PLACE_TYPES: raise ValueError("Please select a supported place type")

    def submit_complaint(self, name: str, email: str, location: str, description: str, affected_people: int = 0, created_at: Optional[str] = None, refresh: bool = True, city: str = "Not specified", place_type: str = "Public Area", place_name: str = "") -> dict:
        affected_people = int(affected_people)
        city = city.strip() or "Not specified"
        place_type = place_type.strip() or "Public Area"
        place_name = place_name.strip()
        self.validate_submission(name, email, location, description, affected_people, city, place_type)
        analysis = analyze_complaint(name, email, location, description, affected_people)
        existing = self.db.all_complaints()
        complaint_id = self._next_complaint_id(existing)
        now = created_at or utc_now_iso()
        record = {"complaint_id": complaint_id, "name": name.strip(), "email": email.strip(), "city": city, "place_type": place_type, "place_name": place_name, "location": location.strip(), "description": description.strip(), "affected_people": analysis["extracted"]["affected_people"], "category": analysis["category"], "match_score": analysis["match_score"], "severity": analysis["severity"]["level"], "severity_score": analysis["severity"]["score"], "priority": analysis["priority"]["level"], "priority_score": analysis["priority"]["score"], "urgency": analysis["urgency"]["level"], "urgency_score": analysis["urgency"]["score"], "department": analysis["department"], "extracted_location": analysis["extracted"]["location"], "duration_days": analysis["extracted"]["duration_days"], "summary": analysis["summary"], "analysis": analysis, "created_at": now, "updated_at": now, "status": "Open"}
        self.db.insert_complaint(record)
        record["analysis"] = analysis
        record["similar_complaints"] = top_similar(record, existing)
        if refresh:
            self.refresh_incidents(); self.refresh_warnings()
        record["related_incident"] = self._find_incident(complaint_id)
        return record

    @staticmethod
    def _next_complaint_id(existing: list[dict]) -> str:
        numbers = [int(match.group(1)) for item in existing if (match := re.match(r"CMP-(\d+)$", item.get("complaint_id", "")))]
        return f"CMP-{max(numbers, default=0) + 1:04d}"

    def _find_incident(self, complaint_id: str) -> Optional[dict]:
        for incident in self.db.list_incidents():
            if complaint_id in incident["complaint_ids"]: return incident
        return None

    def refresh_incidents(self) -> list[dict]:
        incidents = detect_incidents(self.db.all_complaints()); self.db.replace_incidents(incidents); return incidents

    def refresh_warnings(self) -> list[dict]:
        warnings = generate_warnings(self.db.all_complaints()); self.db.replace_warnings(warnings); return warnings

    def reanalyze_all(self) -> None:
        for item in self.db.all_complaints():
            self.db.update_analysis(item["complaint_id"], analyze_complaint(item["name"], item["email"], item["location"], item["description"], item["affected_people"]))
        self.refresh_incidents(); self.refresh_warnings()

    def dashboard_payload(self, city: str = "") -> dict:
        all_complaints = self.db.all_complaints(city)
        recent = self.db.list_complaints(200, city=city)
        incidents = self.db.list_incidents(active_only=True, city=city) if not city else detect_incidents(all_complaints)
        warnings = self.db.list_warnings(city) if not city else generate_warnings(all_complaints)
        counts = {"total": len(all_complaints), "critical": sum(item["priority"] == "CRITICAL" for item in all_complaints), "high": sum(item["priority"] == "HIGH" for item in all_complaints), "active_incidents": len(incidents), "early_warnings": len(warnings), "resolved": sum(item["status"] == "Resolved" for item in all_complaints)}
        return {"counts": counts, "trends": calculate_trends(all_complaints), "recent_complaints": [self.public_complaint(item) for item in recent[:20]], "incidents": incidents[:20], "warnings": warnings[:20], "city": city or "All cities"}

    @staticmethod
    def public_complaint(item: dict) -> dict:
        return {"complaint_id": item["complaint_id"], "city": item.get("city", "Not specified"), "place_type": item.get("place_type", "Public Area"), "place_name": item.get("place_name", ""), "category": item["category"], "location": item["extracted_location"] or item["location"], "priority": item["priority"], "severity": item["severity"], "urgency": item["urgency"], "status": item["status"], "created_at": item["created_at"], "description": item["description"], "summary": item["summary"]}

    def complaint_detail(self, complaint_id: str) -> Optional[dict]:
        item = self.db.get_complaint(complaint_id)
        if not item: return None
        previous = [row for row in self.db.all_complaints() if row["complaint_id"] != complaint_id]
        item["similar_complaints"] = top_similar(item, previous)
        item["related_incident"] = self._find_incident(complaint_id)
        return item

    def load_demo_data(self, csv_path: Optional[Path] = None) -> int:
        path = csv_path or DATA_DIR / "sample_complaints.csv"
        inserted = 0
        with path.open(newline="", encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                self.submit_complaint(row["name"], row["email"], row["location"], row["description"], int(row["affected_people"]), row["created_at"], refresh=False, city=row.get("city", "Not specified"), place_type=row.get("place_type", "Public Area"), place_name=row.get("place_name", ""))
                inserted += 1
        self.refresh_incidents(); self.refresh_warnings(); return inserted
