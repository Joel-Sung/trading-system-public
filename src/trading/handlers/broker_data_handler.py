from datetime import datetime

import pandas as pd
from broker.broker_service import BrokerService
from common.types.market import (
    MarketAssets,
    MarketBarPeriod,
    MarketOrder,
    MarketPosition,
)
from strategy.base_strategy import BaseStrategy


class BrokerDataHandler:
    def __init__(
        self,
        broker_service: BrokerService,
        strategy: BaseStrategy,
        period: MarketBarPeriod,
    ) -> None:
        self.broker_service = broker_service
        self.strategy = strategy
        self.period = period

    def get_broker_data(
        self, end_time: datetime
    ) -> tuple[
        MarketAssets,
        list[MarketPosition],
        list[MarketOrder],
        pd.DataFrame,
    ]:
        assets = self.broker_service.get_assets()
        positions = self.broker_service.get_positions()
        orders = self.broker_service.get_orders()
        market_data = self.broker_service.get_market_data(
            number_of_bars=self.strategy.min_bars_req_for_inds,
            period=self.period,
            end_time=end_time,
        )
        return assets, positions, orders, market_data

