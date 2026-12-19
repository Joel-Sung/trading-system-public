import math
from collections.abc import Callable
from datetime import datetime, timedelta
from typing import TypeVar

import pandas as pd

from broker.client.broker_client import BrokerClient
from common.types.exception import MyValueError
from common.types.market import (
    Action,
    MarketAssets,
    MarketBarPeriod,
    MarketOrder,
    MarketPosition,
    OrderType,
    TradeType,
)
from common.types.system import SystemOrder
from common.types.ticker import Ticker
from common.util.broker_util import retry_on_rate_limit
from common.util.datetime_util import get_current_dt
from common.util.logger_util import Logger, LogLevel

T = TypeVar("T")


class BrokerService:
    """
    Interface layer between the trading engine and a BrokerClient.
    Owns the multi-call strategies (looping, pagination, rate limit retries)
    so that BrokerClient only exposes basic broker API calls.
    """

    def __init__(
        self,
        broker: BrokerClient,
        ticker_filter: list[Ticker] | None = None,
        logger: Logger | None = None,
    ):
        """
        ticker_filter limits the tickers market data is retrieved for, defaulting to all.
        logger logs every broker API call and rate limit retry.
        """
        self.broker = broker
        self.ticker_filter = list(ticker_filter) if ticker_filter else list(Ticker)
        self.logger = logger

    def get_name(self) -> str:
        return self.broker.get_name()

    def _call(self, api_name: str, func: Callable[[], T], **params) -> T:
        """
        Logs and runs a single broker API call, retrying when the broker rate limits it.
        params are the call's arguments, only used for logging.
        """
        if self.logger is not None:
            self.logger.log(
                source="BrokerService",
                log_datetime=get_current_dt(),
                log_level=LogLevel.INFO,
                message="Calling broker API",
                additional_info={"api": api_name, **params},
            )
        return retry_on_rate_limit(func, logger=self.logger)

    def get_assets(self) -> MarketAssets:
        return self._call("get_assets", self.broker.get_assets)

    def get_positions(self) -> list[MarketPosition]:
        return self._call("get_positions", self.broker.get_positions)

    def get_orders(self) -> list[MarketOrder]:
        return self._call("get_orders", self.broker.get_orders)

    def get_trading_fees(
        self, shares: float, price: float, trade_type: TradeType
    ) -> float:
        return self.broker.get_trading_fees(
            shares=shares, price=price, trade_type=trade_type
        )

    def place_limit_order(
        self, ticker: Ticker, quantity: int, action: Action, limit_price: float
    ):
        return self._call(
            "place_limit_order",
            lambda: self.broker.place_limit_order(
                ticker=ticker,
                quantity=quantity,
                action=action,
                limit_price=limit_price,
            ),
            ticker=ticker,
            quantity=quantity,
            action=action,
            limit_price=limit_price,
        )

    def place_stop_order(
        self, ticker: Ticker, quantity: int, action: Action, stop_price: float
    ):
        return self._call(
            "place_stop_order",
            lambda: self.broker.place_stop_order(
                ticker=ticker,
                quantity=quantity,
                action=action,
                stop_price=stop_price,
            ),
            ticker=ticker,
            quantity=quantity,
            action=action,
            stop_price=stop_price,
        )

    def place_limit_stop_order(
        self,
        ticker: Ticker,
        quantity: int,
        action: Action,
        limit_price: float,
        stop_price: float,
    ):
        return self._call(
            "place_limit_stop_order",
            lambda: self.broker.place_limit_stop_order(
                ticker=ticker,
                quantity=quantity,
                action=action,
                limit_price=limit_price,
                stop_price=stop_price,
            ),
            ticker=ticker,
            quantity=quantity,
            action=action,
            limit_price=limit_price,
            stop_price=stop_price,
        )

    def _place_order(self, order: SystemOrder) -> None:
        if order.order_type == OrderType.LMT:
            return self.place_limit_order(
                ticker=order.ticker,
                quantity=order.quantity,
                action=order.action,
                limit_price=order.limit_price,
            )

        if order.order_type == OrderType.STP:
            return self.place_stop_order(
                ticker=order.ticker,
                quantity=order.quantity,
                action=order.action,
                stop_price=order.stop_price,
            )

        if order.order_type == OrderType.LMT_STP:
            return self.place_limit_stop_order(
                ticker=order.ticker,
                quantity=order.quantity,
                action=order.action,
                limit_price=order.limit_price,
                stop_price=order.stop_price,
            )

        raise MyValueError(
            "Unsupported order type",
            order=order,
        )

    def place_orders(self, system_orders: list[SystemOrder]) -> None:
        for order in system_orders:
            self._place_order(order)

    def _get_market_data_for_ticker(
        self,
        ticker: Ticker,
        lookback_period: int,
        end_time: datetime,
        period: MarketBarPeriod = MarketBarPeriod.DAY,
    ) -> pd.DataFrame:
        """
        Retrieves the latest lookback_period bars of a ticker with a single API call.
        The broker returns trading days only, sorted by datetime and without
        duplicates, so no further cleaning is needed.
        """
        begin_time = end_time - timedelta(
            days=self._calendar_days_for_bars(lookback_period)
        )
        data = self._call(
            "get_market_data",
            lambda: self.broker.get_market_data(
                ticker=ticker,
                begin_time=begin_time,
                end_time=end_time,
                period=period,
            ),
            ticker=ticker,
            begin_time=begin_time,
            end_time=end_time,
            period=period,
        )

        return data.tail(lookback_period)

    @staticmethod
    def _calendar_days_for_bars(bars: int) -> int:
        # 7 calendar days per 5 trading days, plus room for market holidays
        return math.ceil(bars * 7 / 5) + bars // 10 + 10

    def get_market_data(
        self,
        number_of_bars: int,
        end_time: datetime,
        period: MarketBarPeriod = MarketBarPeriod.DAY,
    ) -> pd.DataFrame:
        """
        Retrieves market data of the tickers in the ticker filter as a single DataFrame.
        """
        ticker_dfs: list[pd.DataFrame] = []
        for ticker in self.ticker_filter:
            ticker_df = self._get_market_data_for_ticker(
                ticker=ticker,
                lookback_period=number_of_bars,
                period=period,
                end_time=end_time,
            )
            if not ticker_df.empty:
                ticker_dfs.append(ticker_df)

        if not ticker_dfs:
            return pd.DataFrame()

        return pd.concat(ticker_dfs, ignore_index=True)

    def __str__(self) -> str:
        return f"Broker Service ({self.broker})"
