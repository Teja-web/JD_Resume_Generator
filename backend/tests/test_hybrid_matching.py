import unittest
from services.resume_service import (
    _score_hard_requirement,
    _weighted_requirement_score,
)


PYTHON_REQUIREMENT = {
    "type": "hard",
    "name": "Python",
    "canonical_name": "python",
    "category": "programming_language",
    "requirement_level": "required",
    "minimum_years": 4,
    "weight": 0.9,
    "source_text": "Four years of Python experience required.",
}


class HybridMatchingTests(unittest.TestCase):
    def test_experience_shortfall_produces_partial_score(self):
        result = _score_hard_requirement(
            PYTHON_REQUIREMENT,
            {
                "skills": ["Python"],
                "resume_text": "Python developer",
                "years_of_experience": 2,
            },
        )

        self.assertEqual(result["evidence_score"], 0.5)
        self.assertEqual(result["ranking_score"], 0.5)
        self.assertFalse(result["matched"])

    def test_no_evidence_keeps_ranking_floor_separate(self):
        result = _score_hard_requirement(
            PYTHON_REQUIREMENT,
            {
                "skills": ["Java"],
                "resume_text": "Java developer",
                "years_of_experience": 5,
            },
        )

        self.assertEqual(result["evidence_score"], 0)
        self.assertGreaterEqual(result["ranking_score"], 0.05)
        self.assertFalse(result["matched"])

    def test_weighted_score_uses_ranking_scores(self):
        score = _weighted_requirement_score(
            [
                {"ranking_score": 1.0},
                {"ranking_score": 0.5},
            ],
            [
                {"weight": 0.9},
                {"weight": 0.3},
            ],
        )
        self.assertEqual(score, 0.875)

if __name__ == "__main__":
    unittest.main()
