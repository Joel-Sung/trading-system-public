from datetime import datetime

import pandas as pd

from broker.client.broker_client import BrokerClient
from common.types.market import OrderType
from common.types.system import SystemOrder
from common.types.ticker import Ticker
from common.util.logger_util import Logger, LogLevel
from indicator.indicator_types import Indicator
from portfolio.portfolio import Portfolio
from strategy.base_strategy import BaseStrategy
from trading.handlers.orders.sub_handler.entry_handler import EntryHandler
from trading.handlers.orders.sub_handler.mode_handler import ModeHandler
from trading.handlers.orders.sub_handler.pyramid_handler import PyramidHandler
from trading.handlers.orders.sub_handler.stop_handler import StopHandler


class OrderHandler:
    """Coordinates order creation for new and existing ticker positions."""

    def __init__(
        self, strategy: BaseStrategy, broker: BrokerClient, logger: Logger
    ) -> None:
        self.strategy = strategy
        self.broker = broker
        self.logger = logger
        self.entry_handler = EntryHandler(
            strategy=strategy,
            logger=logger,
        )
        self.mode_handler = ModeHandler(
            strategy=strategy,
            logger=logger,
        )
        self.stop_handler = StopHandler(
            strategy=strategy,
            logger=logger,
        )
        self.pyramid_handler = PyramidHandler(
            strategy=strategy,
            logger=logger,
        )

    def create_system_orders(
        self,
        portfolio: Portfolio,
        market_data: pd.DataFrame,
    ) -> list[SystemOrder]:
        system_orders = []
        for ticker, ticker_data in market_data.groupby(Indicator.TICKER, sort=False):
            bar_data = ticker_data.iloc[-1]
            system_orders.extend(
                self._create_system_orders_for_ticker(
                    bar_datetime=bar_data[Indicator.DATETIME],
                    ticker=ticker,
                    portfolio=portfolio,
                    ticker_data=ticker_data,
                    bar_data=bar_data,
                )
            )
        return system_orders

    def _create_system_orders_for_ticker(
        self,
        bar_datetime: datetime,
        ticker: Ticker,
        portfolio: Portfolio,
        ticker_data: pd.DataFrame,
        bar_data: pd.Series,
    ) -> list[SystemOrder]:
        if len(ticker_data) < self.strategy.min_bars_req_for_entry:
            self.logger.log(
                source="PositionManager",
                log_datetime=bar_datetime,
                log_level=LogLevel.WARNING,
                message="Not enough bars required for entry model",
                additional_info={
                    "required": self.strategy.min_bars_req_for_entry,
                    "available": len(ticker_data),
                },
            )
            return []

        if portfolio.get_open_campaign(ticker=ticker) is None:
            return self.entry_handler.create(
                bar_datetime=bar_datetime,
                portfolio=portfolio,
                ticker=ticker,
                ticker_data=ticker_data,
                bar_data=bar_data,
            )

        return self._manage_existing_campaign(
            bar_datetime=bar_datetime,
            portfolio=portfolio,
            ticker=ticker,
            ticker_data=ticker_data,
            bar_data=bar_data,
        )

    def _manage_existing_campaign(
        self,
        bar_datetime: datetime,
        portfolio: Portfolio,
        ticker: Ticker,
        ticker_data: pd.DataFrame,
        bar_data: pd.Series,
    ) -> list[SystemOrder]:
        portfolio.update_with_current_bar(
            ticker=ticker,
            current_bar=bar_data,
            broker=self.broker,
        )

        self.mode_handler.update(
            bar_datetime=bar_datetime,
            portfolio=portfolio,
            ticker=ticker,
            ticker_data=ticker_data,
        )

        stop_orders = self.stop_handler.create(
            bar_datetime=bar_datetime,
            portfolio=portfolio,
            ticker=ticker,
            bar_data=bar_data,
        )

        # Don't add to a campaign that is being exited
        if any(order.order_type == OrderType.LMT for order in stop_orders):
            return stop_orders

        pyramid_orders = self.pyramid_handler.create(
            bar_datetime=bar_datetime,
            portfolio=portfolio,
            ticker=ticker,
            bar_data=bar_data,
        )
        return [*stop_orders, *pyramid_orders]

    def __str__(self) -> str:
        indent = "  "
        return (
            f"Position Manager (\n"
            f"{indent}Broker Client : {self.broker}\n"
            f"{indent}Strategy      :\n{self.strategy}"
            f")"
        )
