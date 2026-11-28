from common.types.market import MarketAssets
from portfolio.portfolio import Portfolio


class AccountAlignmentHandler:
    def align(
        self,
        portfolio: Portfolio | None,
        market_assets: MarketAssets,
    ) -> Portfolio:
        if portfolio is None:
            portfolio = Portfolio(initial_equity=market_assets.net_liquidation)

        portfolio.cash_balance = market_assets.cash_balance
        portfolio.cash_available_for_trading = market_assets.cash_available_for_trading
        return portfolio
