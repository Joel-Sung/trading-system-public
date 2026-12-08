from abc import ABC, abstractmethod

import pandas as pd
from common.types.mode import Mode
from portfolio.campaign import Campaign


class BaseEntryModel(ABC):
    def __init__(self, disable_long: bool = False, disable_short: bool = False):
        self.disable_long = disable_long
        self.disable_short = disable_short

    @property
    @abstractmethod
    def min_bars_req_for_inds(self) -> int:
        pass

    @property
    @abstractmethod
    def min_bars_req_for_signals(self) -> int:
        pass

    @abstractmethod
    def _add_indicators(self, market_data: pd.DataFrame) -> pd.DataFrame:
        """
        Adds the indicators the model needs to market_data. Called by
        prepare_data, which BaseStrategy only calls once market_data is
        validated to contain the ticker, datetime and OHLC columns.
        """

    def prepare_data(self, market_data: pd.DataFrame) -> pd.DataFrame:
        """
        Adds the model's indicators. Column validation and the sector are
        handled by BaseStrategy.prepare_data before this is called.
        """
        return self._add_indicators(market_data)

    @abstractmethod
    def get_long_signal(self, ticker_data: pd.DataFrame) -> bool:
        """
        ticker_data holds all of the ticker's bars up to the current one, with
        the latest bar last. The model decides which bars to use.
        """

    @abstractmethod
    def get_short_signal(self, ticker_data: pd.DataFrame) -> bool:
        """See get_long_signal for ticker_data."""

    @abstractmethod
    def get_new_mode(self, campaign: Campaign, ticker_data: pd.DataFrame) -> Mode:
        """
        Returns the mode the open campaign should be in on this bar, which is
        its current mode if no change is needed. Models that don't use modes
        should return Mode.NONE.
        """

    def __str__(self):
        return ""
