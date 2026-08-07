import unittest
from unittest.mock import patch

from schemas import JobRequirement
from services.groq_parser import normalise_job_requirement_payload
from services.resume_service import (
    _combined_match_score,
    _required_requirements_match,
    _score_hard_requirement,
    _search_soft_requirements,
    _whole_jd_semantic_scores,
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

    def test_combined_score_includes_whole_jd_semantics(self):
        self.assertEqual(_combined_match_score(0.5, 0.4, 0.8), 0.54)

    @patch("services.resume_service.search_best_resume_chunks_per_resume")
    def test_whole_jd_score_averages_best_chunks(self, search_chunks):
        search_chunks.return_value = [
            {"resume_id": 1, "similarity": 0.75, "text": "first"},
            {"resume_id": 1, "similarity": 0.475, "text": "second"},
            {"resume_id": 1, "similarity": 0.2, "text": "third"},
            {"resume_id": 2, "similarity": 0.31, "text": "other"},
        ]

        scores = _whole_jd_semantic_scores([0.1, 0.2])

        self.assertEqual(scores[1], 0.5)
        self.assertEqual(scores[2], 0.2)
        search_chunks.assert_called_once_with(
            [0.1, 0.2],
            chunks_per_resume=3,
        )

    def test_required_alternatives_need_only_one_match(self):
        requirements = [
            {
                "requirement_level": "required",
                "alternative_group": "server_language",
            },
            {
                "requirement_level": "required",
                "alternative_group": "server_language",
            },
        ]
        scores = [
            {"matched": True, "ranking_score": 1.0},
            {"matched": False, "ranking_score": 0.05},
        ]

        self.assertTrue(_required_requirements_match(requirements, scores))
        self.assertEqual(
            _weighted_requirement_score(
                scores,
                [{**requirements[0], "weight": 0.9}, {**requirements[1], "weight": 0.9}],
            ),
            1.0,
        )

    def test_legacy_payload_infers_alternative_groups(self):
        payload = {
            "requirements": [
                {
                    "type": "hard",
                    "name": "Node.js",
                    "canonical_name": "node.js",
                    "category": "programming_language",
                    "requirement_level": "required",
                    "minimum_years": None,
                    "graduation_years": [],
                    "weight": 0.9,
                    "source_text": "Strong proficiency in at least one server-side language (e.g. Node.js, Python, Java, Go)",
                },
                {
                    "type": "hard",
                    "name": "Python",
                    "canonical_name": "python",
                    "category": "programming_language",
                    "requirement_level": "required",
                    "minimum_years": None,
                    "graduation_years": [],
                    "weight": 0.9,
                    "source_text": "Strong proficiency in at least one server-side language (e.g. Node.js, Python, Java, Go)",
                },
            ]
        }

        normalise_job_requirement_payload(payload)

        self.assertEqual(
            payload["requirements"][0]["alternative_group"],
            payload["requirements"][1]["alternative_group"],
        )

    def test_unexpected_categories_are_mapped_before_validation(self):
        requirements = [
            {"category": "database", "type": "hard"},
            {"category": "performance", "type": "hard"},
            {"category": "code-quality", "type": "hard"},
            {"category": "unexpected_new_category", "type": "soft"},
        ]

        normalise_job_requirement_payload({"requirements": requirements})

        self.assertTrue(
            all(
                requirement["category"] == "domain_knowledge"
                for requirement in requirements
            )
        )
        self.assertTrue(
            all(requirement["type"] == "hard" for requirement in requirements)
        )

    def test_only_structured_categories_remain_hard(self):
        requirements = [
            {
                "type": "hard",
                "name": "Python",
                "canonical_name": "python",
                "category": "programming_language",
                "requirement_level": "required",
                "minimum_years": None,
                "graduation_years": [],
                "weight": 0.9,
                "source_text": "Python is required",
            },
            {
                "type": "soft",
                "name": "Two years of experience",
                "canonical_name": "experience",
                "category": "experience",
                "requirement_level": "required",
                "minimum_years": 2,
                "graduation_years": [],
                "weight": 0.9,
                "source_text": "Two years of experience required",
            },
        ]

        normalise_job_requirement_payload({"requirements": requirements})

        self.assertEqual(requirements[0]["type"], "soft")
        self.assertEqual(requirements[1]["type"], "hard")
        for requirement in requirements:
            JobRequirement.model_validate(requirement)

    def test_required_semantic_requirement_must_match(self):
        requirements = [
            {
                "requirement_level": "required",
                "alternative_group": None,
            }
        ]

        self.assertFalse(
            _required_requirements_match(
                requirements,
                [{"matched": False, "ranking_score": 0.49}],
            )
        )

    @patch("services.resume_service.embed_text", return_value=[0.1, 0.2])
    @patch(
        "services.resume_service.search_resume_chunks",
        return_value=[
            {
                "resume_id": 1,
                "similarity": 0.75,
                "text": "Built Python APIs and automation services.",
            }
        ],
    )
    def test_soft_search_does_not_apply_hard_requirement_filters(
        self,
        search_resume_chunks,
        _embed_text,
    ):
        scores = _search_soft_requirements(
            [
                {
                    "name": "Python development",
                    "source_text": "Strong Python development skills",
                    "canonical_name": "python_development",
                }
            ],
            10,
        )

        kwargs = search_resume_chunks.call_args.kwargs
        self.assertNotIn("graduation_years", kwargs)
        self.assertNotIn("minimum_experience", kwargs)
        self.assertEqual(scores[1][0]["ranking_score"], 1.0)
        self.assertTrue(scores[1][0]["matched"])

if __name__ == "__main__":
    unittest.main()
