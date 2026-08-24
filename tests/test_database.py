import tempfile
import unittest
from pathlib import Path

from app.database import Database
from app.services import CivicPulseService

class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.database = Database(Path(self.tempdir.name) / "test.db")
        self.service = CivicPulseService(self.database)

    def tearDown(self):
        self.tempdir.cleanup()

    def test_schema_and_submission(self):
        self.assertGreater(self.database.count("departments"), 0)
        item = self.service.submit_complaint("Test User", "test@example.com", "Block B", "Water leakage for 3 days affecting 12 people", 12)
        self.assertEqual(item["complaint_id"], "CMP-0001")
        self.assertEqual(self.database.count("complaints"), 1)
        self.assertEqual(self.service.complaint_detail("CMP-0001")["category"], "Water")

    def test_validation(self):
        with self.assertRaises(ValueError):
            self.service.submit_complaint("", "bad", "", "", -1)

if __name__ == "__main__":
    unittest.main()
