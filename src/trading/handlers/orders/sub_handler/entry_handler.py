from datetime import datetime

import pandas as pd
from common.types.exception import MyValueError
from common.types.market import TradeType
from common.types.system import SystemOrder
from common.types.ticker import Ticker
from common.util.logger_util import Logger
from portfolio.portfolio import Portfolio
from strategy.base_strategy import BaseStrategy
from trading.handlers.orders.sub_handler.leg_order_handler import LegOrderHandler


class EntryHandler:
    def __init__(
        self,
        strategy: BaseStrategy,
        logger: Logger,
    ) -> None:
        self.strategy = strategy
        self.logger = logger
        self.leg_order_handler = LegOrderHandler(strategy=strategy, logger=logger)

    def create(
        self,
        bar_datetime: datetime,
        portfolio: Portfolio,
        ticker: Ticker,
        ticker_data: pd.DataFrame,
        bar_data: pd.Series,
    ) -> list[SystemOrder]:
        long_signal = self.strategy.get_long_signal(ticker_data=ticker_data)
        short_signal = self.strategy.get_short_signal(ticker_data=ticker_data)
        if not long_signal and not short_signal:
            return []

        if long_signal and short_signal:
            raise MyValueError(
                "Entry model generated both a long and short signal.",
                entry_model=self.strategy.entry_model,
                ticker=ticker,
                bar_datetime=bar_datetime,
                long_signal=long_signal,
                short_signal=short_signal,
                bar_data=bar_data,
            )

        return self.leg_order_handler.create(
            bar_datetime=bar_datetime,
            portfolio=portfolio,
            ticker=ticker,
            trade_type=TradeType.LONG if long_signal else TradeType.SHORT,
            bar_data=bar_data,
        )
