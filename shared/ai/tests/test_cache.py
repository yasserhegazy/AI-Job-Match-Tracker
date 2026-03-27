"""Tests for LLM response caching."""

from unittest.mock import patch

from shared.ai.cache import _build_cache_key, get_cached_response, set_cached_response


class TestBuildCacheKey:
    def test_deterministic(self):
        kwargs = {"messages": [{"role": "user", "content": "hi"}], "model": "gpt-4o", "temperature": 0.7}
        key1 = _build_cache_key(**kwargs)
        key2 = _build_cache_key(**kwargs)
        assert key1 == key2

    def test_different_inputs_produce_different_keys(self):
        key1 = _build_cache_key(messages=[{"role": "user", "content": "a"}], model="gpt-4o", temperature=0.7)
        key2 = _build_cache_key(messages=[{"role": "user", "content": "b"}], model="gpt-4o", temperature=0.7)
        assert key1 != key2

    def test_different_models_produce_different_keys(self):
        msgs = [{"role": "user", "content": "hi"}]
        key1 = _build_cache_key(messages=msgs, model="gpt-4o", temperature=0.7)
        key2 = _build_cache_key(messages=msgs, model="gpt-4o-mini", temperature=0.7)
        assert key1 != key2

    def test_prefix(self):
        key = _build_cache_key(messages=[], model="m", temperature=0.0)
        assert key.startswith("llm:response:")


class TestGetSetCachedResponse:
    @patch("shared.ai.cache.cache")
    def test_cache_miss_returns_none(self, mock_cache):
        mock_cache.get.return_value = None
        result = get_cached_response(messages=[], model="m", temperature=0.0)
        assert result is None

    @patch("shared.ai.cache.cache")
    def test_cache_hit_returns_data(self, mock_cache):
        expected = {"title": "Engineer"}
        mock_cache.get.return_value = expected
        result = get_cached_response(
            messages=[{"role": "user", "content": "hi"}],
            model="gpt-4o",
            temperature=0.3,
        )
        assert result == expected

    @patch("shared.ai.cache.cache")
    def test_set_cached_response_calls_cache_set(self, mock_cache):
        set_cached_response(
            messages=[{"role": "user", "content": "hi"}],
            model="gpt-4o",
            temperature=0.3,
            response={"data": "test"},
            ttl=600,
        )
        mock_cache.set.assert_called_once()
        args = mock_cache.set.call_args
        assert args[1]["timeout"] == 600 or args[0][2] == 600
