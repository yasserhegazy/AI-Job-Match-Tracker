"""Tests for token usage tracking and cost estimation."""

import pytest

from shared.ai.token_tracker import estimate_cost, log_usage


class TestEstimateCost:
    def test_known_model_gpt4o(self):
        cost = estimate_cost(model="gpt-4o", prompt_tokens=1000, completion_tokens=1000)
        # gpt-4o: 0.005/1k input + 0.015/1k output = 0.005 + 0.015 = 0.02
        assert cost == pytest.approx(0.02, abs=1e-6)

    def test_known_model_gpt4o_mini(self):
        cost = estimate_cost(model="gpt-4o-mini", prompt_tokens=1000, completion_tokens=1000)
        # gpt-4o-mini: 0.00015/1k input + 0.0006/1k output = 0.00075
        assert cost == pytest.approx(0.00075, abs=1e-6)

    def test_unknown_model_returns_zero(self):
        cost = estimate_cost(model="unknown-model", prompt_tokens=1000, completion_tokens=1000)
        assert cost == 0.0

    def test_zero_tokens(self):
        cost = estimate_cost(model="gpt-4o", prompt_tokens=0, completion_tokens=0)
        assert cost == 0.0

    def test_fractional_tokens(self):
        cost = estimate_cost(model="gpt-4o", prompt_tokens=500, completion_tokens=200)
        expected = (500 / 1000) * 0.005 + (200 / 1000) * 0.015
        assert cost == pytest.approx(expected, abs=1e-6)


class TestLogUsage:
    def test_returns_record_dict(self):
        record = log_usage(
            user_id=1,
            task_type="job_parsing",
            model="gpt-4o-mini",
            prompt_tokens=500,
            completion_tokens=200,
        )
        assert record["user_id"] == 1
        assert record["task_type"] == "job_parsing"
        assert record["model"] == "gpt-4o-mini"
        assert record["prompt_tokens"] == 500
        assert record["completion_tokens"] == 200
        assert record["total_tokens"] == 700
        assert "estimated_cost_usd" in record
        assert record["estimated_cost_usd"] >= 0

    def test_log_usage_cost_matches_estimate(self):
        record = log_usage(
            user_id=42,
            task_type="semantic_scoring",
            model="gpt-4o",
            prompt_tokens=1000,
            completion_tokens=500,
        )
        expected_cost = estimate_cost(model="gpt-4o", prompt_tokens=1000, completion_tokens=500)
        assert record["estimated_cost_usd"] == pytest.approx(expected_cost)
