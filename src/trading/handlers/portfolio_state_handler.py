import pandas as pd
from common.types.market import MarketAssets, MarketPosition
from portfolio.portfolio import Portfolio
from trading.handlers.align_data_handler import AlignDataHandler


class PortfolioStateHandler:
    def __init__(
        self,
        align_data_handler: AlignDataHandler,
    ) -> None:
        self.align_data_handler = align_data_handler

    def align(
        self,
        portfolio: Portfolio | None,
        assets: MarketAssets,
        positions: list[MarketPosition],
        market_data: pd.DataFrame,
    ) -> Portfolio:
        if portfolio is None:
            portfolio = Portfolio(initial_equity=assets.net_liquidation)

        portfolio = self.align_data_handler.align_campaigns(
            portfolio=portfolio,
            market_positions=positions,
            market_data=market_data,
        )

        return self.align_data_handler.align_portfolio(
            portfolio=portfolio,
            market_assets=assets,
        )
