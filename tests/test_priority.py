import unittest

from app.priority import calculate_priority, detect_urgency

class PriorityTests(unittest.TestCase):
    def test_priority_reasons_and_level(self):
        severity = {"level": "HIGH", "score": 50}
        urgency = detect_urgency("Emergency gas smell in laboratory", "Education", severity)
        result = calculate_priority("Emergency gas smell in laboratory", "Education", "Block B", 60, 4, severity, urgency["level"])
        self.assertIn(result["level"], {"HIGH", "CRITICAL"})
        self.assertGreater(len(result["reasons"]), 2)

if __name__ == "__main__":
    unittest.main()
