import logging
from collections.abc import Callable
from time import sleep
from typing import TypeVar

from common.types.exception import APIRateLimitExceededError

T = TypeVar("T")

logger = logging.getLogger(__name__)

DEFAULT_RATE_LIMIT_RETRIES = 5
DEFAULT_RATE_LIMIT_DELAY = 60.0


def retry_on_rate_limit(
    func: Callable[[], T],
    retries: int = DEFAULT_RATE_LIMIT_RETRIES,
    delay: float = DEFAULT_RATE_LIMIT_DELAY,
) -> T:
    """
    Calls func, waiting and retrying when it raises APIRateLimitExceededError.
    Waits the error's retry_after if the broker provided one, otherwise delay.
    Makes at most `retries` attempts, then re-raises the last error.
    """
    for attempt in range(1, retries + 1):
        try:
            return func()
        except APIRateLimitExceededError as error:
            if attempt == retries:
                raise

            wait = error.retry_after if error.retry_after is not None else delay
            logger.warning(
                "Broker API rate limit hit (attempt %d/%d): %s Retrying in %.0fs.",
                attempt,
                retries,
                error,
                wait,
            )
            sleep(wait)

    raise ValueError("retries must be at least 1")
