from datetime import datetime
from unittest.mock import MagicMock

import pandas as pd
import pytest
from common.types.market import Action, OrderType
from common.types.system import SystemOrder
from common.types.ticker import Ticker
from common.util.logger_util import LogLevel
from mail.email_service import EmailService
from portfolio.portfolio import Portfolio
from trading.handlers.broker.broker_handler import BrokerHandler
from trading.trading_engine import TradingEngine


def make_engine(portfolio: Portfolio, storage_service=None) -> TradingEngine:
    strategy = MagicMock()
    engine = TradingEngine(
        broker_service=MagicMock(),
        strategy=strategy,
        storage_service=storage_service if storage_service is not None else MagicMock(),
        email_service=MagicMock(),
        logger=MagicMock(),
    )
    engine.broker_handler = MagicMock()
    engine.broker_handler.get_broker_data.return_value = (
        MagicMock(),
        [],
        [],
        pd.DataFrame({"ticker": [Ticker.AAPL], "close": [100.0]}),
    )
    engine.align_handler = MagicMock()
    engine.align_handler.align.return_value = portfolio
    engine.order_handler = MagicMock()
    engine.order_handler.create_system_orders.return_value = []
    return engine


def test_run_saves_aligned_portfolio():
    portfolio = Portfolio(initial_equity=10_000.0)
    engine = make_engine(portfolio)

    result = engine.run(datetime(2026, 1, 6))

    assert result is portfolio
    engine.storage_service.save_portfolio.assert_called_once_with(portfolio)


def test_run_saves_portfolio_that_can_be_loaded(database_service, add_leg):
    portfolio = Portfolio(initial_equity=10_000.0)
    add_leg(portfolio, Ticker.AAPL)
    engine = make_engine(portfolio, storage_service=database_service)

    engine.run(datetime(2026, 1, 6))

    assert database_service.get_portfolio() == portfolio


def test_run_passes_prepared_bars_to_order_handler():
    prepared_bars = pd.DataFrame(
        {"ticker": [Ticker.AAPL], "close": [100.0], "indicator": [1.0]}
    )
    portfolio = Portfolio(initial_equity=10_000.0)
    expected_orders = [
        SystemOrder(
            ticker=Ticker.AAPL,
            action=Action.BUY,
            order_type=OrderType.MKT,
            quantity=10.0,
            submitted_dt=datetime(2026, 1, 6),
        ),
        SystemOrder(
            ticker=Ticker.NVDA,
            action=Action.BUY,
            order_type=OrderType.MKT,
            quantity=5.0,
            submitted_dt=datetime(2026, 1, 6),
        ),
    ]
    engine = make_engine(portfolio)
    raw_bars = engine.broker_handler.get_broker_data.return_value[3]
    engine.strategy.prepare_data.return_value = prepared_bars
    engine.order_handler.create_system_orders.return_value = expected_orders

    engine.run(datetime(2026, 1, 6))

    engine.strategy.prepare_data.assert_called_once_with(raw_bars)
    engine.order_handler.create_system_orders.assert_called_once_with(
        portfolio=portfolio, market_data=prepared_bars
    )
    engine.broker_service.place_orders.assert_called_once_with(expected_orders)


@pytest.mark.parametrize(
    ("owner", "method", "step"),
    [
        ("broker_handler", "get_broker_data", "retrieve broker data"),
        ("strategy", "prepare_data", "prepare market data"),
        ("storage_service", "get_portfolio", "retrieve portfolio"),
        ("align_handler", "align", "align portfolio"),
        ("order_handler", "create_system_orders", "create system orders"),
        ("broker_service", "place_orders", "place system orders"),
        ("storage_service", "backup_portfolio", "back up portfolio"),
        ("storage_service", "save_portfolio", "save portfolio"),
        ("email_service", "send_email_report", "send email report"),
    ],
)
def test_run_reports_each_step_failure_and_stops(owner, method, step):
    engine = make_engine(Portfolio(initial_equity=10_000.0))
    error = RuntimeError("step failure")
    getattr(getattr(engine, owner), method).side_effect = error
    dt = datetime(2026, 1, 6)

    with pytest.raises(RuntimeError) as raised:
        engine.run(dt)

    assert raised.value is error
    log = engine.logger.log.call_args.kwargs
    assert log["log_level"] == LogLevel.ERROR
    assert step in log["message"]
    assert "RuntimeError: step failure" in log["additional_info"]["exception"]
    report_step, details, report_dt = (
        engine.email_service.send_exception_report.call_args.args
    )
    assert report_step == step
    assert "RuntimeError: step failure" in details
    assert report_dt == dt
    if step != "send email report":
        engine.email_service.send_email_report.assert_not_called()
    if step == "place system orders":
        engine.storage_service.backup_portfolio.assert_not_called()
        engine.storage_service.save_portfolio.assert_not_called()


def test_handler_internal_error_reaches_engine():
    engine = make_engine(Portfolio(initial_equity=10_000.0))
    engine.broker_handler = BrokerHandler(
        engine.broker_service, engine.strategy, engine.period
    )
    error = RuntimeError("broker assets failed")
    engine.broker_service.get_assets.side_effect = error

    with pytest.raises(RuntimeError) as raised:
        engine.run(datetime(2026, 1, 6))

    assert raised.value is error
    assert (
        "broker assets failed"
        in engine.email_service.send_exception_report.call_args.args[1]
    )


def test_exception_email_failure_is_logged_without_masking_original():
    engine = make_engine(Portfolio(initial_equity=10_000.0))
    error = RuntimeError("broker failed")
    engine.broker_handler.get_broker_data.side_effect = error
    engine.email_service.send_exception_report.side_effect = OSError("mail failed")

    with pytest.raises(RuntimeError) as raised:
        engine.run(datetime(2026, 1, 6))

    assert raised.value is error
    log = engine.logger.log.call_args.kwargs
    assert log["message"] == "Failed to send exception email report"
    assert "OSError: mail failed" in log["additional_info"]["exception"]


def test_normal_email_failure_attempts_exception_email():
    engine = make_engine(Portfolio(initial_equity=10_000.0))
    client = MagicMock()
    error = OSError("mail delivery failed")
    client.send_email.side_effect = [error, None]
    engine.email_service = EmailService(client, engine.logger)

    with pytest.raises(OSError) as raised:
        engine.run(datetime(2026, 1, 6))

    assert raised.value is error
    assert client.send_email.call_count == 2
    subject, body = client.send_email.call_args.args
    assert "send email report" in subject
    assert "OSError: mail delivery failed" in body
    engine.storage_service.save_portfolio.assert_called_once()


def test_logging_failure_does_not_prevent_exception_email_or_mask_original(caplog):
    engine = make_engine(Portfolio(initial_equity=10_000.0))
    error = RuntimeError("broker failed")
    engine.broker_handler.get_broker_data.side_effect = error
    engine.logger.log.side_effect = OSError("logging failed")

    with pytest.raises(RuntimeError) as raised:
        engine.run(datetime(2026, 1, 6))

    assert raised.value is error
    engine.email_service.send_exception_report.assert_called_once()
    assert "broker failed" in caplog.text
    assert "logging failed" in caplog.text
