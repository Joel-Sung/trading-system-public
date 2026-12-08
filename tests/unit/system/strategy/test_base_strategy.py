import pandas as pd
import pytest
from common.types.exception import MyValueError
from common.types.sector import Sector
from common.util.data_util import TICKER_TO_SECTOR
from indicator.indicator_types import Indicator
from strategy.example_strategy import ExampleStrategy


@pytest.fixture
def strategy() -> ExampleStrategy:
    return ExampleStrategy(lookback_period=2)


@pytest.fixture
def market_data() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "ticker": ["AAPL", "AAPL", "NVDA", "NVDA"],
            "datetime": pd.to_datetime(["2026-01-05", "2026-01-06"] * 2),
            "open": [1.0] * 4,
            "high": [2.0] * 4,
            "low": [0.5] * 4,
            "close": [1.5] * 4,
        }
    )


def test_prepare_data_adds_sector_per_ticker(strategy, market_data):
    prepared = strategy.prepare_data(market_data)

    assert prepared[Indicator.SECTOR].tolist() == [
        TICKER_TO_SECTOR.get("AAPL"),
        TICKER_TO_SECTOR.get("AAPL"),
        TICKER_TO_SECTOR.get("NVDA"),
        TICKER_TO_SECTOR.get("NVDA"),
    ]


def test_prepare_data_keeps_existing_sector(strategy, market_data):
    market_data[Indicator.SECTOR] = Sector.ENERGY

    prepared = strategy.prepare_data(market_data)

    assert (prepared[Indicator.SECTOR] == Sector.ENERGY).all()


def test_prepare_data_does_not_mutate_input(strategy, market_data):
    original = market_data.copy()

    strategy.prepare_data(market_data)

    pd.testing.assert_frame_equal(market_data, original)


@pytest.mark.parametrize(
    "missing_col", ["ticker", "datetime", "open", "high", "low", "close"]
)
def test_prepare_data_raises_when_required_column_missing(
    strategy, market_data, missing_col
):
    with pytest.raises(MyValueError, match=missing_col):
        strategy.prepare_data(market_data.drop(columns=[missing_col]))
