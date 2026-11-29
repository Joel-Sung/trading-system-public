from datetime import datetime

import pandas as pd
from common.types.market import Action, OrderType, TradeType
from common.types.system import SystemOrder
from common.types.ticker import Ticker
from common.util.logger_util import Logger, LogLevel
from indicator.indicator_types import Indicator
from portfolio.campaign import Campaign
from portfolio.leg import Leg
from portfolio.portfolio import Portfolio
from strategy.base_strategy import BaseStrategy


class StopHandler:
    def __init__(self, strategy: BaseStrategy, logger: Logger) -> None:
        self.strategy = strategy
        self.logger = logger

    def create(
        self,
        bar_datetime: datetime,
        portfolio: Portfolio,
        ticker: Ticker,
        bar_data: pd.Series,
    ) -> list[SystemOrder]:
        current_price = bar_data[Indicator.CLOSE]
        campaign: Campaign = portfolio.get_open_campaign(ticker=ticker)
        if campaign is None:
            return []

        new_stops: list[float] = self.strategy.get_new_stops(
            current_price=current_price, campaign=campaign
        )
        legs: list[Leg] = campaign.open_legs.copy()
        stop_orders: list[SystemOrder] = []
        for index, leg in enumerate(legs):
            prev_stop_price = leg.current_stop_price
            new_stop_price = new_stops[index]

            if prev_stop_price != new_stop_price:
                leg.move_stop(new_stop_price=new_stops[index])
                self.logger.log(
                    source="StopHandler",
                    log_datetime=bar_datetime,
                    log_level=LogLevel.INFO,
                    message="Moved leg stop",
                    additional_info={
                        "prev_stop_price": prev_stop_price,
                        "new_stop_price": new_stop_price,
                        "leg": leg,
                    },
                )

            if leg.is_pending:
                continue

            stop_orders.append(
                SystemOrder(
                    ticker=ticker,
                    action=Action.SELL
                    if leg.trade_type == TradeType.LONG
                    else Action.BUY,
                    order_type=OrderType.STP,
                    quantity=leg.current_qty,
                    submitted_dt=bar_datetime,
                    stop_price=new_stop_price,
                )
            )
        return list(reversed(stop_orders))
