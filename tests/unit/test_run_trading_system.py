import importlib.util
import sys
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from common.types.exception import MyValueError
from trading import trading_engine_factory as factory_module

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "run_trading_system.py"


@pytest.fixture
def script(monkeypatch):
    spec = importlib.util.spec_from_file_location("run_trading_system", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    # Keep the real .env and all external services out of the tests.
    monkeypatch.setattr(module, "load_dotenv", MagicMock())
    monkeypatch.setattr(module, "EmailFactory", MagicMock())
    monkeypatch.setattr(sys, "argv", ["run_trading_system.py"])
    for name in module.REQUIRED_ENV_VARS:
        monkeypatch.setenv(name, "value")
    monkeypatch.setenv("ENV", "prod")
    monkeypatch.setenv("STRATEGY", "Example")
    return module


def sent_emails(script):
    return script.EmailFactory.create.return_value.send_email


def test_all_missing_env_vars_are_reported_together(script, monkeypatch):
    monkeypatch.delenv("TIGER_ID")
    monkeypatch.setenv("AWS_EMAIL", " ")
    monkeypatch.delenv("STRATEGY")

    with pytest.raises(MyValueError) as error:
        script.main()

    assert error.value.context["missing"] == "TIGER_ID, AWS_EMAIL, STRATEGY"
    script.EmailFactory.create.assert_not_called()


def test_strategy_env_var_not_required_with_cli_strategy(script, monkeypatch):
    monkeypatch.delenv("STRATEGY")

    script.check_required_env_vars("Example")


@pytest.mark.parametrize("send_error", [None, RuntimeError("SES down")])
def test_setup_error_is_emailed_and_reraised(script, monkeypatch, send_error):
    monkeypatch.setenv("STRATEGY", "nope")
    sent_emails(script).side_effect = send_error

    with pytest.raises(MyValueError, match="Unknown strategy"):
        script.main()

    sent_emails(script).assert_called_once()
    assert "Unknown strategy" in sent_emails(script).call_args.args[1]


def test_engine_is_created_and_run(script, monkeypatch, capsys):
    mocks = {name: MagicMock() for name in ("TigerClient", "BrokerService")}
    mocks["StorageFactory"] = MagicMock()
    for name, mock in mocks.items():
        monkeypatch.setattr(factory_module, name, mock)
    run = MagicMock()
    engines = []
    monkeypatch.setattr(
        factory_module.TradingEngine,
        "run",
        lambda engine: (engines.append(engine), run()),
    )
    monkeypatch.setattr(sys, "argv", ["run_trading_system.py", "--test"])
    monkeypatch.setenv("TIGER_ACCOUNT", "account")
    monkeypatch.setenv("AWS_S3_BUCKET", "bucket")

    script.main()

    run.assert_called_once_with()
    assert engines[0].test_mode is True
    assert mocks["TigerClient"].call_args.kwargs["account"] == "account"
    assert mocks["BrokerService"].call_args.kwargs["ticker_filter"] == ["AAPL"]
    assert mocks["StorageFactory"].create.call_args.kwargs["s3_bucket"] == "bucket"
    output = capsys.readouterr().out
    assert "Initialized trading engine. strategy: ExampleStrategy" in output
    assert "Test mode enabled. tickers: AAPL" in output


def test_engine_run_error_is_not_emailed_twice(script, monkeypatch):
    engine = MagicMock()
    engine.run.side_effect = RuntimeError("step failed")
    monkeypatch.setattr(
        script.TradingEngineFactory, "create", MagicMock(return_value=engine)
    )

    with pytest.raises(RuntimeError, match="step failed"):
        script.main()

    sent_emails(script).assert_not_called()
