from datetime import datetime
from unittest.mock import MagicMock

import pandas as pd
from common.types.market import Action, OrderType
from common.types.system import SystemOrder
from common.types.ticker import Ticker
from portfolio.portfolio import Portfolio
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
