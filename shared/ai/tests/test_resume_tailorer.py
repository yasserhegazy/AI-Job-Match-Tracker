"""Tests for the resume tailoring engine."""

from unittest.mock import MagicMock, patch

from shared.ai.generation.resume_tailorer import ResumeTailorer
from shared.ai.prompts.resume_tailoring import build_resume_tailoring_prompt

SAMPLE_RESUME = {
    "summary": "Backend developer with 3 years of experience.",
    "experience": [
        {
            "company": "Acme",
            "role": "Developer",
            "bullets": ["Built REST APIs", "Managed databases"],
        }
    ],
    "skills": ["Python", "Django", "SQL"],
}

SAMPLE_JOB_REQ = {
    "title": "Senior Backend Engineer",
    "requiredSkills": ["Python", "AWS", "Docker"],
}


class TestBuildResumeTailoringPrompt:
    def test_returns_two_messages(self):
        messages = build_resume_tailoring_prompt(
            resume_data=SAMPLE_RESUME,
            job_requirements=SAMPLE_JOB_REQ,
        )
        assert len(messages) == 2
        assert messages[0]["role"] == "system"
        assert messages[1]["role"] == "user"

    def test_includes_match_analysis_when_provided(self):
        messages = build_resume_tailoring_prompt(
            resume_data=SAMPLE_RESUME,
            job_requirements=SAMPLE_JOB_REQ,
            match_analysis={"overallScore": 70},
        )
        assert "70" in messages[1]["content"]


class TestResumeTailorer:
    def _make_tailorer(self):
        provider = MagicMock()
        return ResumeTailorer(provider), provider

    @patch("shared.ai.generation.resume_tailorer.get_cached_response", return_value=None)
    @patch("shared.ai.generation.resume_tailorer.set_cached_response")
    def test_tailor_calls_provider(self, mock_set_cache, mock_get_cache):
        tailorer, provider = self._make_tailorer()
        provider.complete_json.return_value = {
            "summary": {
                "original": "Old summary",
                "tailored": "New summary",
                "changes": "Targeted for role",
            },
            "experience": [],
            "skills": {
                "original": ["Python"],
                "tailored": ["Python", "AWS"],
                "changes": "Added AWS",
            },
            "additionalSuggestions": ["Add Docker certs"],
        }

        result = tailorer.tailor(
            resume_data=SAMPLE_RESUME,
            job_requirements=SAMPLE_JOB_REQ,
        )
        assert result["summary"]["tailored"] == "New summary"
        assert "additionalSuggestions" in result
        provider.complete_json.assert_called_once()

    @patch("shared.ai.generation.resume_tailorer.get_cached_response")
    def test_tailor_returns_cached(self, mock_get_cache):
        mock_get_cache.return_value = {"summary": {"tailored": "Cached"}}
        tailorer, provider = self._make_tailorer()

        result = tailorer.tailor(
            resume_data=SAMPLE_RESUME,
            job_requirements=SAMPLE_JOB_REQ,
        )
        assert result["summary"]["tailored"] == "Cached"
        provider.complete_json.assert_not_called()
