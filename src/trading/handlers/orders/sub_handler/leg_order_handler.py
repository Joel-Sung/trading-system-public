from datetime import datetime

import pandas as pd
from common.types.market import Action, OrderType, TradeType
from common.types.system import SystemOrder
from common.types.ticker import Ticker
from common.util.logger_util import Logger, LogLevel
from indicator.indicator_types import Indicator
from portfolio.portfolio import Portfolio
from strategy.base_strategy import BaseStrategy


class LegOrderHandler:
    def __init__(self, strategy: BaseStrategy, logger: Logger) -> None:
        self.strategy = strategy
        self.logger = logger

    def create(
        self,
        bar_datetime: datetime,
        portfolio: Portfolio,
        ticker: Ticker,
        trade_type: TradeType,
        bar_data: pd.Series,
    ) -> list[SystemOrder]:
        campaign = portfolio.get_open_campaign(ticker=ticker)
        leg_num = campaign.next_leg_num if campaign is not None else 0
        limit_price = bar_data[Indicator.CLOSE]
        qty = self.strategy.calculate_qty(
            portfolio=portfolio,
            bar_data=bar_data,
            leg_num=leg_num,
        )
        qty = round(qty, 3)
        if qty == 0:
            return []

        r_value = self.strategy.get_r_value(current_bar=bar_data, campaign=campaign)
        stop_price = (
            limit_price - r_value
            if trade_type == TradeType.LONG
            else limit_price + r_value
        )
        limit_stop_order = SystemOrder(
            ticker=ticker,
            action=Action.BUY if trade_type == TradeType.LONG else Action.SELL,
            order_type=OrderType.LMT_STP,
            quantity=qty,
            submitted_dt=bar_datetime,
            limit_price=limit_price,
            stop_price=stop_price,
        )
        self.logger.log(
            source="PositionManager",
            log_datetime=bar_datetime,
            log_level=LogLevel.INFO,
            message="Created leg limit stop order",
            additional_info={
                "leg num": leg_num,
                "limit_stop_order": limit_stop_order,
            },
        )

        leg = portfolio.create_pending_leg(
            ticker=ticker,
            trade_type=trade_type,
            order_price=limit_price,
            order_qty=qty,
            order_datetime=bar_datetime,
            stop_price=stop_price,
        )
        self.logger.log(
            source="PositionManager",
            log_datetime=bar_datetime,
            log_level=LogLevel.INFO,
            message="Created pending leg",
            additional_info={"leg": leg},
        )

        return [limit_stop_order]
