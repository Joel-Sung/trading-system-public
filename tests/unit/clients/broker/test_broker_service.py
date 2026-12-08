from datetime import datetime, timedelta
from unittest.mock import MagicMock, call

import pandas as pd
import pytest
from broker.broker_service import BrokerService
from common.types.exception import APIRateLimitExceededError, MyValueError
from common.types.market import Action, OrderType
from common.types.system import SystemOrder
from common.types.ticker import Ticker
from common.util.broker_util import DEFAULT_RATE_LIMIT_RETRIES


@pytest.fixture
def broker() -> MagicMock:
    return MagicMock()


@pytest.fixture
def service(broker) -> BrokerService:
    return BrokerService(broker)


def make_order(
    ticker: Ticker,
    action: Action,
    order_type: OrderType,
    qty: float,
    limit_price: float | None = None,
    stop_price: float | None = None,
) -> SystemOrder:
    return SystemOrder(
        ticker=ticker,
        action=action,
        order_type=order_type,
        quantity=qty,
        submitted_dt=datetime(2026, 1, 6, 9, 30),
        limit_price=limit_price,
        stop_price=stop_price,
    )


class TestPlaceOrders:
    def test_places_each_order_type_with_the_matching_broker_call_in_order(
        self, service: BrokerService, broker: MagicMock
    ):
        orders = [
            make_order(
                ticker=Ticker.AAPL,
                action=Action.SELL,
                order_type=OrderType.STP,
                qty=5.5,
                stop_price=90.0,
            ),
            make_order(
                ticker=Ticker.AAPL,
                action=Action.BUY,
                order_type=OrderType.LMT,
                qty=10,
                limit_price=100.0,
            ),
            make_order(
                ticker=Ticker.AAPL,
                action=Action.SELL,
                order_type=OrderType.LMT_STP,
                qty=4,
                limit_price=100.0,
                stop_price=105.0,
            ),
        ]

        service.place_orders(orders)

        assert broker.method_calls == [
            call.place_stop_order(
                ticker=Ticker.AAPL, quantity=5.5, action=Action.SELL, stop_price=90.0
            ),
            call.place_limit_order(
                ticker=Ticker.AAPL, quantity=10, action=Action.BUY, limit_price=100.0
            ),
            call.place_limit_stop_order(
                ticker=Ticker.AAPL,
                quantity=4,
                action=Action.SELL,
                limit_price=100.0,
                stop_price=105.0,
            ),
        ]

    def test_no_orders_places_nothing(self, service: BrokerService, broker: MagicMock):
        assert service.place_orders([]) is None
        assert broker.method_calls == []

    @pytest.mark.parametrize(
        "unsupported",
        [
            make_order(
                ticker=Ticker.AAPL,
                action=Action.BUY,
                qty=10.0,
                order_type=OrderType.MKT,
            ),
        ],
    )
    def test_unsupported_order_type_raises(
        self, service: BrokerService, broker: MagicMock, unsupported: SystemOrder
    ):
        with pytest.raises(MyValueError, match="Unsupported order type"):
            service.place_orders([unsupported])

        assert broker.method_calls == []


class TestRateLimitRetry:
    @pytest.fixture(autouse=True)
    def sleep_mock(self, monkeypatch: pytest.MonkeyPatch) -> MagicMock:
        mock = MagicMock()
        monkeypatch.setattr("common.util.broker_util.sleep", mock)
        return mock

    def test_retries_a_rate_limited_call_after_the_default_delay(
        self, service: BrokerService, broker: MagicMock, sleep_mock: MagicMock
    ):
        broker.get_positions.side_effect = [APIRateLimitExceededError(), ["position"]]

        assert service.get_positions() == ["position"]
        sleep_mock.assert_called_once_with(60.0)

    def test_waits_for_the_retry_after_given_by_the_broker(
        self, service: BrokerService, broker: MagicMock, sleep_mock: MagicMock
    ):
        broker.get_orders.side_effect = [
            APIRateLimitExceededError(retry_after=7),
            [],
        ]

        service.get_orders()

        sleep_mock.assert_called_once_with(7)

    def test_gives_up_after_the_last_attempt(
        self, service: BrokerService, broker: MagicMock, sleep_mock: MagicMock
    ):
        broker.get_assets.side_effect = APIRateLimitExceededError()

        with pytest.raises(APIRateLimitExceededError):
            service.get_assets()

        assert broker.get_assets.call_count == DEFAULT_RATE_LIMIT_RETRIES
        assert sleep_mock.call_count == DEFAULT_RATE_LIMIT_RETRIES - 1

    def test_retries_order_placement(
        self, service: BrokerService, broker: MagicMock, sleep_mock: MagicMock
    ):
        broker.place_stop_order.side_effect = [APIRateLimitExceededError(), "id"]

        result = service.place_stop_order(
            ticker=Ticker.AAPL, quantity=1, action=Action.SELL, stop_price=1.0
        )

        assert result == "id"
        assert broker.place_stop_order.call_count == 2


class TestLogging:
    @pytest.fixture(autouse=True)
    def sleep_mock(self, monkeypatch: pytest.MonkeyPatch) -> MagicMock:
        mock = MagicMock()
        monkeypatch.setattr("common.util.broker_util.sleep", mock)
        return mock

    def test_logs_each_api_call_with_its_arguments(self, broker: MagicMock):
        logger = MagicMock()
        service = BrokerService(broker, logger=logger)

        service.get_assets()
        service.place_stop_order(
            ticker=Ticker.AAPL, quantity=1, action=Action.SELL, stop_price=1.0
        )

        infos = [c.kwargs["additional_info"] for c in logger.log.call_args_list]
        assert infos == [
            {"api": "get_assets"},
            {
                "api": "place_stop_order",
                "ticker": Ticker.AAPL,
                "quantity": 1,
                "action": Action.SELL,
                "stop_price": 1.0,
            },
        ]

    def test_logs_rate_limit_retries_with_the_same_logger(self, broker: MagicMock):
        logger = MagicMock()
        service = BrokerService(broker, logger=logger)
        broker.get_orders.side_effect = [APIRateLimitExceededError(), []]

        service.get_orders()

        messages = [c.kwargs["message"] for c in logger.log.call_args_list]
        assert messages == [
            "Calling broker API",
            "Broker API rate limit hit, retrying",
        ]


class TestGetMarketData:
    def test_only_retrieves_the_tickers_in_the_ticker_filter(self, broker: MagicMock):
        broker.get_market_data.return_value = pd.DataFrame()
        service = BrokerService(broker, ticker_filter=[Ticker.AAPL])

        service.get_market_data(number_of_bars=5, end_time=datetime(2016, 3, 1))

        assert [c.kwargs["ticker"] for c in broker.get_market_data.call_args_list] == [
            Ticker.AAPL
        ]

    def test_walks_back_from_the_given_clock_instead_of_the_real_time(
        self, broker: MagicMock
    ):
        simulated_now = datetime(2016, 3, 1)
        broker.get_market_data.return_value = pd.DataFrame()
        service = BrokerService(broker)

        service.get_market_data(number_of_bars=5, end_time=simulated_now)

        assert broker.get_market_data.call_count == len(Ticker)
        for call_args in broker.get_market_data.call_args_list:
            assert call_args.kwargs["end_time"] == simulated_now
            assert call_args.kwargs["begin_time"] == simulated_now - timedelta(
                days=BrokerService._calendar_days_for_bars(5)
            )
