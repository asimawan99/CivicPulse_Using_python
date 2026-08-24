import unittest

from app.similarity import complaint_similarity, jaccard_similarity, top_similar

class SimilarityTests(unittest.TestCase):
    def test_jaccard(self):
        self.assertAlmostEqual(jaccard_similarity({"water", "leak"}, {"water", "pipe"}), 1 / 3)

    def test_location_and_category_increase_similarity(self):
        first = {"description": "water leakage near block b", "tokens": {"water", "leakage", "block", "b"}, "category": "Water", "location": "Block B"}
        second = {"description": "pipe burst in block b", "tokens": {"pipe", "burst", "block", "b"}, "category": "Water", "location": "Block B"}
        self.assertGreater(complaint_similarity(first, second), .25)

    def test_top_five(self):
        first = {"complaint_id": "CMP-0001", "description": "water leakage block b", "tokens": {"water", "leakage", "block", "b"}, "category": "Water", "location": "Block B", "created_at": "2026-01-01"}
        previous = [dict(first, complaint_id=f"CMP-{n:04d}") for n in range(2, 10)]
        self.assertEqual(len(top_similar(first, previous, 5)), 5)

if __name__ == "__main__":
    unittest.main()
