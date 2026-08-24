import tempfile
import unittest
from pathlib import Path
from app.database import Database
from app.services import CivicPulseService

class ContextTests(unittest.TestCase):
    def test_city_and_place_type_are_stored(self):
        with tempfile.TemporaryDirectory() as folder:
            db = Database(Path(folder) / "context.db")
            service = CivicPulseService(db)
            item = service.submit_complaint("Context User", "context@example.org", "Gate 2", "Internet outage at the university", 25, city="Lahore", place_type="University", place_name="Punjab University")
            saved = service.complaint_detail(item["complaint_id"])
            self.assertEqual(saved["city"], "Lahore")
            self.assertEqual(saved["place_type"], "University")
            self.assertEqual(service.dashboard_payload("Lahore")["counts"]["total"], 1)

if __name__ == "__main__":
    unittest.main()
