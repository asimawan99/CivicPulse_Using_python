import unittest
from datetime import date, timedelta

from app.incidents import detect_incidents
from app.trends import calculate_trends
from app.warnings import generate_warnings

class TrendTests(unittest.TestCase):
    def records(self):
        today = date.today()
        rows = []
        for index in range(8):
            rows.append({"complaint_id": f"CMP-{index:04d}", "category": "Water", "location": "Block B", "extracted_location": "Block B", "priority": "HIGH", "description": "water leakage pipe burst near block b", "tokens": {"water", "leakage", "pipe", "burst", "block", "b"}, "created_at": (today - timedelta(days=index)).isoformat() + "T10:00:00+00:00"})
        return rows

    def test_trends(self):
        result = calculate_trends(self.records(), 7)
        self.assertEqual(sum(item["value"] for item in result["daily"]), 7)
        self.assertTrue(result["category"])

    def test_incidents(self):
        incidents = detect_incidents(self.records())
        self.assertEqual(len(incidents), 1)
        self.assertEqual(incidents[0]["complaint_count"], 8)

    def test_warnings(self):
        records = self.records()
        records.extend([{**records[0], "complaint_id": f"CMP-10{index}", "created_at": (date.today() - timedelta(days=28 + index)).isoformat() + "T10:00:00+00:00"} for index in range(2)])
        warnings = generate_warnings(records)
        self.assertTrue(warnings)
        self.assertEqual(warnings[0]["issue"], "Water")

if __name__ == "__main__":
    unittest.main()
