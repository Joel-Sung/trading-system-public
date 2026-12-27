from datetime import datetime

import pandas as pd

from common.types.exception import MyValueError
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
            self._validate_new_stop_price(
                new_stop_price=new_stop_price,
                current_price=current_price,
                leg=leg,
            )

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

            exceeds_current_price = (
                new_stop_price >= current_price
                if leg.trade_type == TradeType.LONG
                else new_stop_price <= current_price
            )

            order = SystemOrder(
                ticker=ticker,
                action=Action.SELL if leg.trade_type == TradeType.LONG else Action.BUY,
                order_type=OrderType.LMT if exceeds_current_price else OrderType.STP,
                quantity=leg.current_qty,
                submitted_dt=bar_datetime,
                limit_price=self._get_exit_limit_price(current_price, leg.trade_type)
                if exceeds_current_price
                else None,
                stop_price=None if exceeds_current_price else new_stop_price,
            )
            stop_orders.append(order)

            if exceeds_current_price:
                self.logger.log(
                    source="StopHandler",
                    log_datetime=bar_datetime,
                    log_level=LogLevel.WARNING,
                    message="Stop price exceeds current price, created limit exit order",
                    additional_info={
                        "ticker": ticker,
                        "new_stop_price": new_stop_price,
                        "current_price": current_price,
                        "limit_order": order,
                        "leg": leg,
                    },
                )
        return list(reversed(stop_orders))

    @staticmethod
    def _get_exit_limit_price(current_price: float, trade_type: TradeType) -> float:
        """Below the current price to sell a long, above it to cover a short."""
        EXIT_LIMIT_BUFFER = 0.01
        offset = (
            -EXIT_LIMIT_BUFFER if trade_type == TradeType.LONG else EXIT_LIMIT_BUFFER
        )
        return round(current_price * (1 + offset), 2)

    def _validate_new_stop_price(
        self, new_stop_price: float, current_price: float, leg: Leg
    ) -> None:
        if new_stop_price < 0:
            raise MyValueError(
                "Generated negative stop price.",
                stop_model=self.strategy.stop_model,
                new_stop_price=new_stop_price,
                current_price=current_price,
                trade_leg=leg,
            )
