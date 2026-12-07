from datetime import datetime
from unittest.mock import MagicMock

import pytest
from broker.client.tiger_client import TigerClient
from common.types.exception import APIRateLimitExceededError
from tigeropen.common.exceptions import ApiException


@pytest.fixture
def client() -> TigerClient:
    tiger_client = TigerClient.__new__(TigerClient)
    tiger_client.quote_client = MagicMock()
    return tiger_client


def get_bars(client: TigerClient):
    return client.get_market_data(
        ticker="AAPL", begin_time=datetime(2026, 1, 1), end_time=datetime(2026, 2, 1)
    )


def test_rate_limit_api_exception_becomes_api_rate_limit_exceeded_error(
    client: TigerClient,
):
    client.quote_client.get_bars.side_effect = ApiException(
        4, "5:rate limit error(current limiting interface:kline, up to 60 times per minute)"
    )

    with pytest.raises(APIRateLimitExceededError):
        get_bars(client)


def test_other_api_exceptions_are_not_converted(client: TigerClient):
    client.quote_client.get_bars.side_effect = ApiException(4, "invalid symbol")

    with pytest.raises(ApiException):
        get_bars(client)
