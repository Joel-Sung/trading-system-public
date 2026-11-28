import pandas as pd
from broker.broker_service import BrokerService
from common.types.market import MarketAssets, MarketPosition
from common.util.logger_util import Logger
from portfolio.leg import Leg
from portfolio.portfolio import Portfolio
from strategy.base_strategy import BaseStrategy
from trading.handlers.account_alignment_handler import AccountAlignmentHandler
from trading.handlers.campaign_alignment_handler import AlignmentHandler


class AlignDataHandler:
    """Coordinates broker account and position reconciliation with portfolio state."""

    def __init__(
        self,
        strategy: BaseStrategy,
        broker_service: BrokerService,
        logger: Logger,
    ) -> None:
        self.strategy = strategy
        self.broker_service = broker_service
        self.logger = logger
        self.campaign_alignment_handler = AlignmentHandler(
            strategy=strategy,
            broker_service=broker_service,
            logger=logger,
        )
        self.account_alignment_handler = AccountAlignmentHandler()

    def align_campaigns(
        self,
        portfolio: Portfolio,
        market_positions: list[MarketPosition],
        market_data: pd.DataFrame,
    ) -> Portfolio:
        return self.campaign_alignment_handler.align(
            portfolio=portfolio,
            market_positions=market_positions,
            market_data=market_data,
        )

    def _create_campaign(
        self,
        portfolio: Portfolio,
        position: MarketPosition,
        latest_bar: pd.Series,
    ) -> Leg:
        return self.campaign_alignment_handler.create_campaign(
            portfolio=portfolio,
            position=position,
            latest_bar=latest_bar,
        )

    def _get_fill_price(
        self,
        campaign_cost: float,
        position: MarketPosition,
        qty_diff: float,
        latest_bar: pd.Series,
    ) -> float:
        return self.campaign_alignment_handler.get_fill_price(
            campaign_cost=campaign_cost,
            position=position,
            qty_diff=qty_diff,
            latest_bar=latest_bar,
        )

    def align_portfolio(
        self,
        portfolio: Portfolio | None,
        market_assets: MarketAssets,
    ) -> Portfolio:
        return self.account_alignment_handler.align(
            portfolio=portfolio,
            market_assets=market_assets,
        )
