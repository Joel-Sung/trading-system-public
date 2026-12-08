import logging
from collections.abc import Callable
from time import sleep
from typing import TypeVar

from common.types.exception import APIRateLimitExceededError
from common.util.datetime_util import get_current_dt
from common.util.logger_util import Logger, LogLevel

T = TypeVar("T")

fallback_logger = logging.getLogger(__name__)

DEFAULT_RATE_LIMIT_RETRIES = 5
DEFAULT_RATE_LIMIT_DELAY = 60.0


def _log(
    logger: Logger | None,
    level: LogLevel,
    message: str,
    additional_info: dict,
) -> None:
    if logger is None:
        info = ", ".join(f"{key}: {value}" for key, value in additional_info.items())
        fallback_logger.log(level, "%s. %s", message, info)
        return

    logger.log(
        source="BrokerUtil",
        log_datetime=get_current_dt(),
        log_level=level,
        message=message,
        additional_info=additional_info,
    )


def retry_on_rate_limit(
    func: Callable[[], T],
    retries: int = DEFAULT_RATE_LIMIT_RETRIES,
    delay: float = DEFAULT_RATE_LIMIT_DELAY,
    logger: Logger | None = None,
) -> T:
    """
    Calls func, waiting and retrying when it raises APIRateLimitExceededError.
    Waits the error's retry_after if the broker provided one, otherwise delay.
    Makes at most `retries` attempts, then re-raises the last error.
    Retries are logged to logger, or to the module's standard logger if none is given.
    """
    for attempt in range(1, retries + 1):
        try:
            return func()
        except APIRateLimitExceededError as error:
            if attempt == retries:
                _log(
                    logger,
                    LogLevel.ERROR,
                    "Broker API rate limit hit, giving up",
                    {"attempt": f"{attempt}/{retries}", "error": error},
                )
                raise

            wait = error.retry_after if error.retry_after is not None else delay
            _log(
                logger,
                LogLevel.WARNING,
                "Broker API rate limit hit, retrying",
                {
                    "attempt": f"{attempt}/{retries}",
                    "error": error,
                    "retry in (s)": f"{wait:.0f}",
                },
            )
            sleep(wait)

    raise ValueError("retries must be at least 1")
