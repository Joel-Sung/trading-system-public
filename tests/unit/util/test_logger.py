import logging
from datetime import datetime

import pytest
from common.util.logger_util import Logger, LogLevel
from dotenv import load_dotenv


def test_formats_message_with_additional_info(caplog, logger: Logger):
    with caplog.at_level(logging.INFO, logger="test"):
        logger.log(
            source="AlignDataHandler",
            log_datetime=datetime(2026, 1, 6),
            log_level=LogLevel.INFO,
            message="Closed campaign",
            additional_info={"ticker": "AAPL", "qty": 10},
        )

    assert caplog.messages == [
        "[2026-01-06] [AlignDataHandler] Closed campaign. ticker: AAPL, qty: 10"
    ]


def test_omits_additional_info_when_empty(caplog, logger: Logger):
    with caplog.at_level(logging.INFO, logger="test"):
        logger.log("Engine", datetime(2026, 1, 6), LogLevel.INFO, "Started")

    assert caplog.messages == ["[2026-01-06] [Engine] Started."]


def test_uses_the_given_log_level(caplog, logger: Logger):
    with caplog.at_level(logging.DEBUG, logger="test"):
        logger.log("Engine", datetime(2026, 1, 6), LogLevel.WARNING, "Careful")

    assert caplog.records[0].levelno == logging.WARNING


def test_development_logs_to_file(monkeypatch, tmp_path):
    monkeypatch.setenv("ENV", "dev")
    log_path = tmp_path / "logs" / "test.log"
    logger = Logger("test-development-output", log_path)

    logger.log("Engine", datetime(2026, 1, 6), LogLevel.INFO, "Started")

    assert "[Engine] Started." in log_path.read_text()


def test_production_logs_to_stdout_without_creating_file(monkeypatch, tmp_path, capsys):
    monkeypatch.setenv("ENV", "prod")
    log_path = tmp_path / "logs" / "test.log"
    logger = Logger("test-production-output", log_path)

    logger.log("Engine", datetime(2026, 1, 6), LogLevel.INFO, "Started")

    assert "[Engine] Started." in capsys.readouterr().out
    assert not log_path.exists()


def test_process_environment_takes_precedence_over_dotenv(
    monkeypatch, tmp_path, capsys
):
    env_file = tmp_path / ".env"
    env_file.write_text("ENV=dev\n")
    monkeypatch.setenv("ENV", "prod")
    load_dotenv(env_file)
    log_path = tmp_path / "logs" / "test.log"
    logger = Logger("test-dotenv-override", log_path)

    logger.log("Engine", datetime(2026, 1, 6), LogLevel.INFO, "Started")

    assert "[Engine] Started." in capsys.readouterr().out
    assert not log_path.exists()


def test_reconfiguring_logger_replaces_previous_destination(
    monkeypatch, tmp_path, capsys
):
    log_path = tmp_path / "logs" / "test.log"
    monkeypatch.setenv("ENV", "dev")
    Logger("test-switch-output", log_path)
    monkeypatch.setenv("ENV", "prod")
    logger = Logger("test-switch-output", log_path)
    Logger("test-switch-output", log_path)

    logger.log("Engine", datetime(2026, 1, 6), LogLevel.INFO, "Started")

    assert capsys.readouterr().out.count("[Engine] Started.") == 1
    assert "Started" not in log_path.read_text()


@pytest.mark.parametrize("environment", [None, "production"])
def test_missing_or_invalid_environment_is_rejected(monkeypatch, tmp_path, environment):
    if environment is None:
        monkeypatch.delenv("ENV")
    else:
        monkeypatch.setenv("ENV", environment)

    with pytest.raises(ValueError, match="Unsupported ENV"):
        Logger("test-invalid-environment", tmp_path / "test.log")


def test_log_file_path_is_only_required_in_development(monkeypatch):
    monkeypatch.setenv("ENV", "prod")
    Logger("test-no-path")

    monkeypatch.setenv("ENV", "dev")
    with pytest.raises(ValueError, match="log file path is required"):
        Logger("test-no-path")
