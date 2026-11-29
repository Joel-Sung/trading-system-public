from datetime import datetime

import pandas as pd
from common.types.system import SystemOrder
from common.types.ticker import Ticker
from common.util.logger_util import Logger
from portfolio.portfolio import Portfolio
from strategy.base_strategy import BaseStrategy
from trading.handlers.orders.sub_handler.leg_order_handler import LegOrderHandler


class PyramidHandler:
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
        bar_data: pd.Series,
    ) -> list[SystemOrder]:
        campaign = portfolio.get_open_campaign(ticker=ticker)
        if campaign is None or any(leg.is_pending for leg in campaign.open_legs):
            return []
        if not self.strategy.should_pyramid(campaign=campaign):
            return []

        return self.leg_order_handler.create(
            bar_datetime=bar_datetime,
            portfolio=portfolio,
            ticker=ticker,
            trade_type=campaign.trade_type,
            bar_data=bar_data,
        )
