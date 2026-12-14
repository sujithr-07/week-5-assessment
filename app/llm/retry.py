"""Retry policy: only 429 and 5xx, exponential backoff with jitter."""
from __future__ import annotations

import logging

from tenacity import retry, retry_if_exception, stop_after_attempt, wait_exponential_jitter

logger = logging.getLogger("llm.retry")


def status_of(exc: BaseException) -> int | None:
    """Read HTTP status from openai/google exceptions or any duck-typed error."""
    status = getattr(exc, "status_code", None)
    if status is None:
        response = getattr(exc, "response", None)
        status = getattr(response, "status_code", None)
    return status


def is_retryable_error(exc: BaseException) -> bool:
    status = status_of(exc)
    if status is None:
        return False
    return status == 429 or 500 <= status <= 599


def _log_retry(retry_state) -> None:
    outcome = retry_state.outcome
    exc = outcome.exception() if outcome is not None else None
    wait = retry_state.next_action.sleep if retry_state.next_action else 0.0
    logger.warning(
        "attempt %d failed (%s) -> wait %.2fs",
        retry_state.attempt_number,
        status_of(exc) if exc is not None else "unknown",
        wait,
    )


def build_retry(wait=None, stop=None):
    """Factory so tests can inject wait_none()."""
    return retry(
        reraise=True,
        stop=stop or stop_after_attempt(5),
        wait=wait or wait_exponential_jitter(initial=1, max=20, jitter=0.5),
        retry=retry_if_exception(is_retryable_error),
        before_sleep=_log_retry,
    )


llm_retry = build_retry()