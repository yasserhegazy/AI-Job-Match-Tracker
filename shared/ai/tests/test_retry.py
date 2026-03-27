"""Tests for retry logic with exponential backoff."""

from unittest.mock import patch

import pytest

from shared.ai.retry import _is_retryable, with_retry


class _FakeRateLimitError(Exception):
    pass


_FakeRateLimitError.__name__ = "RateLimitError"


class _FakeAuthError(Exception):
    pass


_FakeAuthError.__name__ = "AuthenticationError"


class _FakeInternalServerError(Exception):
    pass


_FakeInternalServerError.__name__ = "InternalServerError"


class _FakeBadRequestError(Exception):
    pass


_FakeBadRequestError.__name__ = "BadRequestError"


class TestIsRetryable:
    def test_rate_limit_is_retryable(self):
        assert _is_retryable(_FakeRateLimitError()) is True

    def test_internal_server_error_is_retryable(self):
        assert _is_retryable(_FakeInternalServerError()) is True

    def test_auth_error_is_not_retryable(self):
        assert _is_retryable(_FakeAuthError()) is False

    def test_bad_request_is_not_retryable(self):
        assert _is_retryable(_FakeBadRequestError()) is False

    def test_timeout_error_is_retryable(self):
        assert _is_retryable(TimeoutError()) is True

    def test_connection_error_is_retryable(self):
        assert _is_retryable(ConnectionError()) is True

    def test_generic_exception_is_not_retryable(self):
        assert _is_retryable(ValueError("oops")) is False


class TestWithRetry:
    def test_success_on_first_try(self):
        result = with_retry(lambda: 42)
        assert result == 42

    @patch("shared.ai.retry.time.sleep")
    def test_retries_on_retryable_error(self, mock_sleep):
        call_count = 0

        def flaky():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise _FakeRateLimitError("rate limited")
            return "success"

        result = with_retry(flaky, max_retries=3)
        assert result == "success"
        assert call_count == 3
        assert mock_sleep.call_count == 2

    def test_raises_immediately_on_non_retryable(self):
        def bad():
            raise _FakeAuthError("invalid key")

        with pytest.raises(_FakeAuthError, match="invalid key"):
            with_retry(bad)

    @patch("shared.ai.retry.time.sleep")
    def test_raises_after_max_retries_exhausted(self, mock_sleep):
        def always_fails():
            raise _FakeRateLimitError("still failing")

        with pytest.raises(_FakeRateLimitError, match="still failing"):
            with_retry(always_fails, max_retries=2)

        assert mock_sleep.call_count == 2
