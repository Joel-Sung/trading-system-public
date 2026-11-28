from datetime import datetime

import pandas as pd
from common.types.ticker import Ticker
from common.util.logger_util import Logger, LogLevel
from portfolio.portfolio import Portfolio
from strategy.base_strategy import BaseStrategy


class ModeHandler:
    def __init__(self, strategy: BaseStrategy, logger: Logger) -> None:
        self.strategy = strategy
        self.logger = logger

    def update(
        self,
        bar_datetime: datetime,
        portfolio: Portfolio,
        ticker: Ticker,
        ticker_data: pd.DataFrame,
    ) -> None:
        campaign = portfolio.get_open_campaign(ticker=ticker)
        if campaign is None:
            return

        new_mode = self.strategy.get_new_mode(
            campaign=campaign, ticker_data=ticker_data
        )
        if new_mode == campaign.mode:
            return

        self.logger.log(
            source="ModeHandler",
            log_datetime=bar_datetime,
            log_level=LogLevel.INFO,
            message="Changed campaign mode",
            additional_info={
                "from": campaign.mode,
                "to": new_mode,
                "campaign": campaign,
            },
        )
        campaign.change_mode(new_mode=new_mode)
