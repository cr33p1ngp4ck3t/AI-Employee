"""Retry handler with exponential backoff for the AI Employee.

Provides a decorator and utility for retrying transient failures
across all watchers and orchestrator components.

Usage:
    @with_retry(max_attempts=3, base_delay=1)
    def call_api():
        ...

    # Or manually:
    retry = RetryHandler(max_attempts=5)
    result = retry.execute(call_api, arg1, arg2)
"""

import logging
import time
from functools import wraps

logger = logging.getLogger(__name__)


class TransientError(Exception):
    """Error that may succeed on retry (network, rate limit, timeout)."""
    pass


class PermanentError(Exception):
    """Error that will not succeed on retry (auth, bad request)."""
    pass


def with_retry(max_attempts: int = 3, base_delay: float = 1.0, max_delay: float = 60.0, backoff_factor: float = 2.0):
    """Decorator for retrying functions with exponential backoff.

    Only retries on TransientError. PermanentError and other exceptions propagate immediately.
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None
            for attempt in range(max_attempts):
                try:
                    return func(*args, **kwargs)
                except PermanentError:
                    raise  # Don't retry permanent errors
                except TransientError as e:
                    last_exception = e
                    if attempt == max_attempts - 1:
                        raise
                    delay = min(base_delay * (backoff_factor ** attempt), max_delay)
                    logger.warning(
                        f"{func.__name__} attempt {attempt + 1}/{max_attempts} failed: {e}. "
                        f"Retrying in {delay:.1f}s..."
                    )
                    time.sleep(delay)
            raise last_exception
        return wrapper
    return decorator


class RetryHandler:
    """Manual retry handler for more control over retry logic."""

    def __init__(
        self,
        max_attempts: int = 3,
        base_delay: float = 1.0,
        max_delay: float = 60.0,
        backoff_factor: float = 2.0,
    ):
        self.max_attempts = max_attempts
        self.base_delay = base_delay
        self.max_delay = max_delay
        self.backoff_factor = backoff_factor

    def execute(self, func, *args, **kwargs):
        """Execute a function with retry logic."""
        last_exception = None
        for attempt in range(self.max_attempts):
            try:
                return func(*args, **kwargs)
            except PermanentError:
                raise
            except (TransientError, ConnectionError, TimeoutError, OSError) as e:
                last_exception = e
                if attempt == self.max_attempts - 1:
                    raise
                delay = min(self.base_delay * (self.backoff_factor ** attempt), self.max_delay)
                logger.warning(
                    f"Attempt {attempt + 1}/{self.max_attempts} failed: {e}. "
                    f"Retrying in {delay:.1f}s..."
                )
                time.sleep(delay)
        raise last_exception


def classify_error(exception: Exception) -> str:
    """Classify an error as transient or permanent for retry decisions."""
    transient_indicators = [
        "timeout", "rate limit", "429", "503", "502", "504",
        "connection", "temporarily", "unavailable", "retry",
    ]
    permanent_indicators = [
        "401", "403", "404", "invalid", "unauthorized", "forbidden",
        "not found", "bad request", "400",
    ]

    error_str = str(exception).lower()

    for indicator in permanent_indicators:
        if indicator in error_str:
            return "permanent"

    for indicator in transient_indicators:
        if indicator in error_str:
            return "transient"

    return "unknown"
