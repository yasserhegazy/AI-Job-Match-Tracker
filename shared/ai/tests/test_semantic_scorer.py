"""Tests for the semantic match scorer."""

from unittest.mock import MagicMock, patch

from shared.ai.prompts.matching import build_semantic_scoring_prompt
from shared.ai.scoring.semantic_scorer import SemanticScorer

SAMPLE_PROFILE = {
    "skills": ["Python", "Django", "PostgreSQL"],
    "experience": [{"company": "Acme", "role": "Backend Developer", "years": 3}],
    "education": [{"degree": "BS Computer Science"}],
    "projects": [{"name": "API Platform", "description": "REST API"}],
}

SAMPLE_REQUIREMENTS = {
    "title": "Senior Backend Engineer",
    "requiredSkills": ["Python", "Django", "AWS"],
    "experienceLevel": "senior",
}


class TestBuildSemanticScoringPrompt:
    def test_returns_two_messages(self):
        messages = build_semantic_scoring_prompt(
            candidate_profile=SAMPLE_PROFILE,
            job_requirements=SAMPLE_REQUIREMENTS,
        )
        assert len(messages) == 2
        assert messages[0]["role"] == "system"
        assert messages[1]["role"] == "user"

    def test_user_message_contains_profile_and_requirements(self):
        messages = build_semantic_scoring_prompt(
            candidate_profile=SAMPLE_PROFILE,
            job_requirements=SAMPLE_REQUIREMENTS,
        )
        user_content = messages[1]["content"]
        assert "Python" in user_content
        assert "Senior Backend Engineer" in user_content


class TestSemanticScorer:
    def _make_scorer(self):
        provider = MagicMock()
        return SemanticScorer(provider), provider

    @patch("shared.ai.scoring.semantic_scorer.get_cached_response", return_value=None)
    @patch("shared.ai.scoring.semantic_scorer.set_cached_response")
    def test_score_returns_result(self, mock_set_cache, mock_get_cache):
        scorer, provider = self._make_scorer()
        provider.complete_json.return_value = {
            "overallScore": 75,
            "componentScores": {
                "skillsMatch": 80,
                "experienceMatch": 70,
                "educationMatch": 60,
                "projectRelevance": 50,
            },
            "evidence": [],
            "strengths": ["Strong Python"],
            "gaps": ["No AWS"],
            "summary": "Good match.",
        }

        result = scorer.score(
            candidate_profile=SAMPLE_PROFILE,
            job_requirements=SAMPLE_REQUIREMENTS,
        )
        assert result["overallScore"] == 75
        assert "strengths" in result
        assert "gaps" in result

    @patch("shared.ai.scoring.semantic_scorer.get_cached_response", return_value=None)
    @patch("shared.ai.scoring.semantic_scorer.set_cached_response")
    def test_score_clamps_overall_score(self, mock_set_cache, mock_get_cache):
        scorer, provider = self._make_scorer()
        provider.complete_json.return_value = {
            "overallScore": 150,
            "componentScores": {
                "skillsMatch": 80,
                "experienceMatch": 70,
                "educationMatch": 60,
                "projectRelevance": 50,
            },
            "evidence": [],
            "strengths": [],
            "gaps": [],
            "summary": "Over-scored.",
        }

        result = scorer.score(
            candidate_profile=SAMPLE_PROFILE,
            job_requirements=SAMPLE_REQUIREMENTS,
        )
        assert result["overallScore"] == 100

    @patch("shared.ai.scoring.semantic_scorer.get_cached_response")
    def test_score_returns_cached(self, mock_get_cache):
        mock_get_cache.return_value = {"overallScore": 42, "cached": True}
        scorer, provider = self._make_scorer()

        result = scorer.score(
            candidate_profile=SAMPLE_PROFILE,
            job_requirements=SAMPLE_REQUIREMENTS,
        )
        assert result["overallScore"] == 42
        provider.complete_json.assert_not_called()
