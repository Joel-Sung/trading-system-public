import pandas as pd

from broker.broker_service import BrokerService
from common.types.market import MarketAssets, MarketPosition
from common.util.logger_util import Logger
from portfolio.portfolio import Portfolio
from strategy.base_strategy import BaseStrategy
from trading.handlers.align.sub_handler.cam_align_handler import CamAlignmentHandler


class AlignHandler:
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
        self.campaign_alignment_handler = CamAlignmentHandler(
            strategy=strategy,
            broker_service=broker_service,
            logger=logger,
        )

    def _align_campaigns(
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

    def _align_portfolio(
        self,
        portfolio: Portfolio | None,
        market_assets: MarketAssets,
    ) -> Portfolio:
        if portfolio is None:
            portfolio = Portfolio(initial_equity=market_assets.net_liquidation)

        portfolio.cash_balance = market_assets.cash_balance
        portfolio.cash_available_for_trading = market_assets.cash_available_for_trading
        return portfolio

    def align(
        self,
        portfolio: Portfolio | None,
        assets: MarketAssets,
        positions: list[MarketPosition],
        market_data: pd.DataFrame,
    ) -> Portfolio:
        if portfolio is None:
            portfolio = Portfolio(initial_equity=assets.net_liquidation)

        portfolio = self._align_campaigns(
            portfolio=portfolio,
            market_positions=positions,
            market_data=market_data,
        )

        portfolio = self._align_portfolio(
            portfolio=portfolio,
            market_assets=assets,
        )

        return portfolio
