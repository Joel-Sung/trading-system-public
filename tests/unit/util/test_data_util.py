import pandas as pd
import pytest

from common.util.data_util import has_ticker_ohlc_columns
from indicator.indicator_types import Indicator


@pytest.mark.parametrize(
    "missing_col",
    [Indicator.TICKER, Indicator.OPEN, Indicator.HIGH, Indicator.LOW, Indicator.CLOSE],
)
def test_has_ticker_ohlc_columns_rejects_each_missing_column(missing_col):
    data = pd.DataFrame(
        columns=[
            Indicator.TICKER,
            Indicator.OPEN,
            Indicator.HIGH,
            Indicator.LOW,
            Indicator.CLOSE,
        ]
    )

    assert has_ticker_ohlc_columns(data)
    assert not has_ticker_ohlc_columns(data.drop(columns=missing_col))
