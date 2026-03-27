"""Tests for the cover letter generator."""

from unittest.mock import MagicMock, patch

import pytest

from shared.ai.generation.cover_letter_generator import CoverLetterGenerator
from shared.ai.prompts.cover_letter import VALID_TONES, build_cover_letter_prompt

SAMPLE_PROFILE = {
    "name": "Jane Doe",
    "skills": ["Python", "Django"],
    "experience": [{"company": "Acme", "role": "Developer"}],
}

SAMPLE_JOB = {
    "title": "Backend Engineer",
    "company": "TechCo",
    "requiredSkills": ["Python"],
}


class TestBuildCoverLetterPrompt:
    def test_returns_two_messages(self):
        messages = build_cover_letter_prompt(
            candidate_profile=SAMPLE_PROFILE,
            job_info=SAMPLE_JOB,
        )
        assert len(messages) == 2

    def test_tone_in_user_message(self):
        messages = build_cover_letter_prompt(
            candidate_profile=SAMPLE_PROFILE,
            job_info=SAMPLE_JOB,
            tone="enthusiastic",
        )
        assert "enthusiastic" in messages[1]["content"]

    def test_invalid_tone_raises(self):
        with pytest.raises(ValueError, match="Invalid tone"):
            build_cover_letter_prompt(
                candidate_profile=SAMPLE_PROFILE,
                job_info=SAMPLE_JOB,
                tone="sarcastic",
            )

    def test_all_valid_tones_accepted(self):
        for tone in VALID_TONES:
            messages = build_cover_letter_prompt(
                candidate_profile=SAMPLE_PROFILE,
                job_info=SAMPLE_JOB,
                tone=tone,
            )
            assert len(messages) == 2


class TestCoverLetterGenerator:
    def _make_generator(self):
        provider = MagicMock()
        return CoverLetterGenerator(provider), provider

    @patch("shared.ai.generation.cover_letter_generator.get_cached_response", return_value=None)
    @patch("shared.ai.generation.cover_letter_generator.set_cached_response")
    def test_generate_calls_provider(self, mock_set_cache, mock_get_cache):
        gen, provider = self._make_generator()
        provider.complete_json.return_value = {
            "opening": "Dear Hiring Manager,",
            "relevantExperience": "I have 3 years...",
            "companyFit": "TechCo's mission...",
            "callToAction": "I look forward to...",
            "fullText": "Full letter text",
            "htmlFormatted": "<p>Full letter</p>",
            "tone": "professional",
            "wordCount": 300,
        }

        result = gen.generate(
            candidate_profile=SAMPLE_PROFILE,
            job_info=SAMPLE_JOB,
        )
        assert result["opening"] == "Dear Hiring Manager,"
        assert result["tone"] == "professional"
        provider.complete_json.assert_called_once()

    def test_generate_invalid_tone_raises(self):
        gen, _ = self._make_generator()
        with pytest.raises(ValueError, match="Invalid tone"):
            gen.generate(
                candidate_profile=SAMPLE_PROFILE,
                job_info=SAMPLE_JOB,
                tone="angry",
            )

    @patch("shared.ai.generation.cover_letter_generator.get_cached_response")
    def test_generate_returns_cached(self, mock_get_cache):
        mock_get_cache.return_value = {"fullText": "Cached letter"}
        gen, provider = self._make_generator()

        result = gen.generate(
            candidate_profile=SAMPLE_PROFILE,
            job_info=SAMPLE_JOB,
        )
        assert result["fullText"] == "Cached letter"
        provider.complete_json.assert_not_called()
