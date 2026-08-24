import unittest

from app.analyzer import analyze_complaint, detect_category
from app.priority import detect_urgency
from app.severity import assess_severity
from app.text_processor import extract_information, normalize_text, tokenize

class AnalyzerTests(unittest.TestCase):
    def test_text_processing(self):
        self.assertEqual(normalize_text("  Water leakage!  Near Block B. "), "water leakage near block b")
        self.assertIn("leakage", tokenize("Water leakage near Block B"))

    def test_information_extraction(self):
        result = extract_information("Since yesterday 30 students are facing water leakage in Block B.", "Campus", 0)
        self.assertEqual(result["duration_days"], 1)
        self.assertEqual(result["affected_people"], 30)
        self.assertEqual(result["location"], "Block B")

    def test_category_detection_uses_multiple_signals(self):
        result = detect_category("There is a water leakage because a pipe burst near Block B")
        self.assertEqual(result["category"], "Water")
        self.assertGreaterEqual(result["match_score"], 70)
        self.assertIn("water leakage", result["matched_signals"])

    def test_severity_and_urgency(self):
        severity = assess_severity("Gas smell and fire danger in laboratory", "Education", 40, 2)
        self.assertIn(severity["level"], {"HIGH", "CRITICAL"})
        urgency = detect_urgency("Gas smell and fire danger in laboratory", "Education", severity)
        self.assertIn(urgency["level"], {"HIGH", "IMMEDIATE"})

    def test_full_analysis(self):
        result = analyze_complaint("Demo User", "demo@example.com", "Campus", "Since yesterday 30 students face water leakage near Block B", 30)
        self.assertEqual(result["category"], "Water")
        self.assertEqual(result["department"], "Water & Sanitation")
        self.assertTrue(result["summary"])
        self.assertTrue(result["priority"]["reasons"])

if __name__ == "__main__":
    unittest.main()
