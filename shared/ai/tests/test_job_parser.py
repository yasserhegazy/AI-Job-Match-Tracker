"""Tests for the AI-powered job description parser."""

from unittest.mock import MagicMock, patch

from shared.ai.parsers.job_parser import JobParser
from shared.ai.parsers.output_validator import validate_llm_output
from shared.ai.prompts.job_parsing import JOB_PARSING_SCHEMA, build_job_parsing_prompt


class TestBuildJobParsingPrompt:
    def test_returns_two_messages(self):
        messages = build_job_parsing_prompt("Some job posting")
        assert len(messages) == 2
        assert messages[0]["role"] == "system"
        assert messages[1]["role"] == "user"

    def test_user_message_contains_content(self):
        raw = "Senior Python Developer at Acme Corp"
        messages = build_job_parsing_prompt(raw)
        assert raw in messages[1]["content"]

    def test_system_message_not_empty(self):
        messages = build_job_parsing_prompt("test")
        assert len(messages[0]["content"]) > 50


class TestJobParser:
    def _make_parser(self):
        provider = MagicMock()
        return JobParser(provider), provider

    @patch("shared.ai.parsers.job_parser.get_cached_response", return_value=None)
    @patch("shared.ai.parsers.job_parser.set_cached_response")
    def test_parse_calls_provider(self, mock_set_cache, mock_get_cache):
        parser, provider = self._make_parser()
        provider.complete_json.return_value = {
            "title": "Engineer",
            "companyName": "Acme",
            "location": "Remote",
            "workModel": "remote",
            "experienceLevel": "mid",
            "salary": None,
            "requiredSkills": ["Python"],
            "preferredSkills": [],
            "responsibilities": ["Build stuff"],
            "requirements": ["3 years exp"],
            "benefits": ["Health"],
            "description": "A great role",
        }

        result = parser.parse("Job posting text")
        assert result["title"] == "Engineer"
        assert result["companyName"] == "Acme"
        provider.complete_json.assert_called_once()

    @patch("shared.ai.parsers.job_parser.get_cached_response")
    def test_parse_returns_cached_result(self, mock_get_cache):
        mock_get_cache.return_value = {"title": "Cached Job"}
        parser, provider = self._make_parser()

        result = parser.parse("anything")
        assert result["title"] == "Cached Job"
        provider.complete_json.assert_not_called()

    @patch("shared.ai.parsers.job_parser.get_cached_response", return_value=None)
    @patch("shared.ai.parsers.job_parser.set_cached_response")
    def test_parse_force_refresh_skips_cache(self, mock_set_cache, mock_get_cache):
        parser, provider = self._make_parser()
        provider.complete_json.return_value = {
            "title": "Fresh",
            "companyName": None,
            "location": None,
            "workModel": None,
            "experienceLevel": None,
            "salary": None,
            "requiredSkills": [],
            "preferredSkills": [],
            "responsibilities": [],
            "requirements": [],
            "benefits": [],
            "description": None,
        }

        result = parser.parse("text", force_refresh=True)
        assert result["title"] == "Fresh"
        # Even with force_refresh, get_cached_response should not have been called
        # because we bypass the cache check entirely
        mock_get_cache.assert_not_called()


class TestOutputValidator:
    def test_valid_output_returns_no_errors(self):
        data = {
            "title": "Engineer",
            "companyName": "Acme",
            "location": "NYC",
            "workModel": "remote",
            "experienceLevel": "mid",
            "salary": None,
            "requiredSkills": ["Python"],
            "preferredSkills": [],
            "responsibilities": [],
            "requirements": [],
            "benefits": [],
            "description": "A role",
        }
        errors = validate_llm_output(data, JOB_PARSING_SCHEMA)
        assert errors == []

    def test_missing_required_field(self):
        data = {"title": "Engineer"}
        errors = validate_llm_output(data, JOB_PARSING_SCHEMA)
        assert any("companyName" in e for e in errors)

    def test_wrong_type_detected(self):
        schema = {
            "properties": {"count": {"type": "integer"}},
            "required": ["count"],
        }
        errors = validate_llm_output({"count": "not a number"}, schema)
        assert len(errors) == 1
        assert "count" in errors[0]

    def test_null_allowed_for_nullable_fields(self):
        schema = {
            "properties": {"name": {"type": ["string", "null"]}},
            "required": ["name"],
        }
        errors = validate_llm_output({"name": None}, schema)
        assert errors == []
