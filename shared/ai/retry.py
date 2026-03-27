import logging
import random
import time
from collections.abc import Callable

logger = logging.getLogger(__name__)

MAX_RETRIES = 3
BASE_DELAY = 1.0
MAX_DELAY = 60.0

# Exception class names that should trigger a retry (checked by name to avoid
# hard-importing the openai package at module level).
_RETRYABLE_ERROR_NAMES = frozenset(
    {
        "RateLimitError",
        "APITimeoutError",
        "InternalServerError",
        "APIConnectionError",
    }
)

_NON_RETRYABLE_ERROR_NAMES = frozenset(
    {
        "AuthenticationError",
        "BadRequestError",
        "PermissionDeniedError",
        "NotFoundError",
    }
)


def _is_retryable(exc: Exception) -> bool:
    """Determine whether an exception warrants a retry."""
    name = type(exc).__name__
    if name in _NON_RETRYABLE_ERROR_NAMES:
        return False
    if name in _RETRYABLE_ERROR_NAMES:
        return True
    # Retry generic timeouts and connection errors
    if isinstance(exc, TimeoutError | ConnectionError):
        return True
    return False


def with_retry[T](fn: Callable[..., T], *, max_retries: int = MAX_RETRIES) -> T:
    """Execute *fn* with exponential backoff on retryable errors.

    Args:
        fn: A zero-argument callable to execute.
        max_retries: Maximum number of retry attempts.

    Raises:
        The last exception if all retries are exhausted, or a non-retryable error immediately.
    """
    last_exc: Exception | None = None

    for attempt in range(max_retries + 1):
        try:
            return fn()
        except Exception as exc:
            last_exc = exc
            if not _is_retryable(exc):
                logger.warning("Non-retryable error (attempt %d/%d): %s", attempt + 1, max_retries + 1, exc)
                raise

            if attempt == max_retries:
                logger.error("All %d retries exhausted: %s", max_retries + 1, exc)
                raise

            delay = min(BASE_DELAY * (2**attempt), MAX_DELAY)
            jitter = random.uniform(0, delay * 0.5)  # noqa: S311
            sleep_time = delay + jitter
            logger.warning(
                "Retryable error (attempt %d/%d), retrying in %.1fs: %s",
                attempt + 1,
                max_retries + 1,
                sleep_time,
                exc,
            )
            time.sleep(sleep_time)

    # Should never reach here, but satisfy type checker
    raise last_exc  # type: ignore[misc]
