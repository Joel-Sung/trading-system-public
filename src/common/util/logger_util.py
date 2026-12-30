import logging
import os
import sys
from datetime import datetime
from enum import IntEnum
from typing import Any

from common.types.exception import MyValueError
from common.util.datetime_util import format_date


class LogLevel(IntEnum):
    DEBUG = logging.DEBUG
    INFO = logging.INFO
    WARNING = logging.WARNING
    ERROR = logging.ERROR
    CRITICAL = logging.CRITICAL


class Logger:
    def __init__(
        self,
        system_name: str,
        log_file_path: str | None = None,
        level: int = logging.INFO,
    ):
        environment = os.environ.get("ENV")
        if environment not in ("dev", "prod"):
            raise MyValueError(
                f"Unsupported ENV {environment!r}; expected 'dev' or 'prod'"
            )

        if environment == "prod":
            handler = logging.StreamHandler(sys.stdout)
        else:
            if not log_file_path:
                raise MyValueError("A log file path is required when ENV is 'dev'.")
            os.makedirs(os.path.dirname(log_file_path), exist_ok=True)
            handler = logging.FileHandler(log_file_path)

        handler.setLevel(level)
        handler.setFormatter(
            logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")
        )
        handler.set_name("common.util.logger_util")

        self.logger = logging.getLogger(system_name)
        self.logger.setLevel(level)
        for existing in self.logger.handlers[:]:
            if existing.get_name() == handler.get_name():
                self.logger.removeHandler(existing)
                existing.close()
        self.logger.addHandler(handler)

    def log(
        self,
        source: str,
        log_datetime: datetime,
        log_level: LogLevel,
        message: str,
        additional_info: dict[str, Any] | None = None,
    ) -> None:
        """
        Logs "[log_datetime] [source] message. key: value, key: value".
        additional_info maps a variable name to its value, e.g. {"leg": leg}.
        """
        text = f"[{format_date(log_datetime)}] [{source}] {message}."
        if additional_info:
            info = ", ".join(
                f"{key}: {value}" for key, value in additional_info.items()
            )
            text = f"{text} {info}"

        self.logger.log(log_level, text)
