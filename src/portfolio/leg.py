import math
from datetime import datetime

import pandas as pd
from broker.client.broker_client import BrokerClient
from common.types.exception import MyValueError
from common.types.market import TradeType
from common.types.sector import Sector
from common.types.ticker import Ticker
from common.util.datetime_util import format_date
from common.util.data_util import TICKER_TO_SECTOR
from indicator.indicator_types import Indicator


class Leg:
    def __init__(
        self,
        # Campaign information
        campaign_id: str,
        leg_number: int,
        ticker: Ticker,
        trade_type: TradeType,
        # Leg information
        order_price: float,
        order_qty: float,
        order_datetime: datetime,
        stop_price: float,
    ) -> None:
        self.campaign_id = campaign_id
        self.leg_number = leg_number
        self.ticker = ticker
        self.trade_type = trade_type

        self.order_price = order_price
        self.order_qty = order_qty
        self.order_datetime = order_datetime

        # Set by fill(); a leg starts as a pending leg with nothing filled
        self.fill_price = 0.0
        self.fill_qty = 0.0
        self.fill_datetime: datetime | None = None
        self.trading_fees = 0.0

        self.initial_stop_price = stop_price

        # Provisional risk based on the order, replaced with the filled values by fill()
        self.risk_per_share = abs(order_price - stop_price)
        self.initial_risk = self.risk_per_share * order_qty

        self.current_qty = 0.0
        self.current_stop_price = stop_price
        self.current_price = order_price
        self.current_absolute_profit = 0.0
        self.current_profit_in_r = 0.0
        self.current_datetime = order_datetime

        self.peak_absolute_profit = self.current_absolute_profit
        self.peak_profit_in_r = self.current_profit_in_r
        self.peak_profit_datetime = order_datetime

        self.is_open = True
        self.sector = TICKER_TO_SECTOR.get(ticker, Sector.UNKNOWN)
        self.leg_id = f"leg_{ticker}_{leg_number}_{format_date(date=order_datetime)}"

        self.exit_datetime = None
        self.avg_exit_price = 0.0
        self.absolute_profit = 0.0
        self.profit_in_r = 0.0
        self.margin_fees = 0.0

    @property
    def current_value(self) -> float:
        return self.current_qty * self.current_price

    @property
    def pending_qty(self) -> float:
        return self.order_qty - self.fill_qty

    @property
    def is_pending(self) -> bool:
        return self.fill_qty == 0

    @property
    def duration_days(self) -> float:
        end_time = self.exit_datetime if not self.is_open else self.current_datetime
        start_time = (
            self.order_datetime if self.fill_datetime is None else self.fill_datetime
        )
        return (end_time - start_time).days

    @property
    def duration_months(self) -> float:
        return self.duration_days / 30.0

    # Returns [Absolute profit, Profit in R]
    def calculate_profit(
        self, current_price: float, qty: float | None = None
    ) -> tuple[float, float]:
        if qty is None:
            qty = self.current_qty

        current_value = qty * current_price
        initial_value = qty * self.fill_price

        if self.trade_type == TradeType.LONG:
            absolute_profit = current_value - initial_value - self.trading_fees
        else:
            absolute_profit = initial_value - current_value - self.trading_fees

        profit_in_r = absolute_profit / self.initial_risk

        return absolute_profit, profit_in_r

    def update_with_current_bar(
        self, current_bar: pd.Series, broker: BrokerClient
    ) -> None:
        current_price = current_bar[Indicator.CLOSE]
        current_datetime = current_bar[Indicator.DATETIME]

        self.current_price = current_price
        self.current_datetime = current_datetime
        self.current_absolute_profit, self.current_profit_in_r = self.calculate_profit(
            current_price=current_price
        )

        if self.current_absolute_profit > self.peak_absolute_profit:
            self.peak_absolute_profit = self.current_absolute_profit
            self.peak_profit_in_r = self.current_profit_in_r
            self.peak_profit_datetime = current_datetime

        if self.trade_type == TradeType.SHORT:
            self.margin_fees += broker.get_margin_interest(
                margin_amount=self.fill_qty * self.fill_price,
                duration_days=1,
            )

    def fill(
        self,
        fill_price: float,
        fill_qty: float,
        fill_datetime: datetime,
        trading_fees: float,
    ) -> None:
        if fill_qty <= 0:
            raise MyValueError(
                "Leg fill qty must be positive",
                leg_id=self.leg_id,
                fill_qty=fill_qty,
            )

        if fill_qty > self.pending_qty and not math.isclose(
            fill_qty, self.pending_qty, abs_tol=1e-9
        ):
            raise MyValueError(
                "Leg fill qty exceeds pending qty",
                leg_id=self.leg_id,
                fill_qty=fill_qty,
                pending_qty=self.pending_qty,
            )

        total_qty = self.fill_qty + fill_qty
        self.fill_price = (
            self.fill_price * self.fill_qty + fill_price * fill_qty
        ) / total_qty
        self.fill_qty = total_qty
        self.current_qty += fill_qty
        if self.fill_datetime is None:
            self.fill_datetime = fill_datetime
        self.trading_fees += trading_fees

        self.risk_per_share = abs(self.fill_price - self.initial_stop_price)
        self.initial_risk = self.risk_per_share * self.fill_qty

        self.current_price = fill_price
        self.current_datetime = fill_datetime
        self.current_absolute_profit, self.current_profit_in_r = self.calculate_profit(
            current_price=fill_price
        )
        if self.current_absolute_profit > self.peak_absolute_profit:
            self.peak_absolute_profit = self.current_absolute_profit
            self.peak_profit_in_r = self.current_profit_in_r
            self.peak_profit_datetime = fill_datetime

    def move_stop(self, new_stop_price: float) -> float:
        self.current_stop_price = new_stop_price
        return self.current_stop_price

    def _update_exit_profits(
        self, exit_price: float, exit_qty: float, exit_datetime: datetime
    ) -> None:
        absolute_profit, profit_in_r = self.calculate_profit(
            current_price=exit_price, qty=exit_qty
        )
        self.absolute_profit += absolute_profit
        self.profit_in_r += profit_in_r
        self.exit_datetime = exit_datetime
        self.avg_exit_price += (exit_price * exit_qty) / self.fill_qty

    def _close(self) -> None:
        self.is_open = False

    # Use this method to cancel a pending leg before it is filled
    def cancel(self, exit_datetime: datetime) -> None:
        self.exit_datetime = exit_datetime
        self._close()

    def sell_qty(
        self,
        qty: float,
        exit_datetime: datetime,
        exit_price: float,
    ) -> None:
        self._update_exit_profits(
            exit_price=exit_price,
            exit_qty=qty,
            exit_datetime=exit_datetime,
        )
        self.current_qty -= qty

        if math.isclose(self.current_qty, 0, abs_tol=1e-9):
            self.current_qty = 0.0
            self._close()

    def __str__(self) -> str:
        return (
            f"Leg("
            f"campaign_id={self.campaign_id}, "
            f"leg_id={self.leg_id}, "
            f"leg_number={self.leg_number}, "
            f"ticker={self.ticker}, "
            f"sector={self.sector}, "
            f"trade_type={self.trade_type}, "
            f"is_open={self.is_open}, "
            f"order_datetime={self.order_datetime.isoformat()}, "
            f"order_price={self.order_price:.3f}, "
            f"order_qty={self.order_qty:.3f}, "
            f"fill_datetime={self.fill_datetime.isoformat() if self.fill_datetime else None}, "
            f"fill_price={self.fill_price:.3f}, "
            f"fill_qty={self.fill_qty:.3f}, "
            f"pending_qty={self.pending_qty:.3f}, "
            f"initial_stop_price={self.initial_stop_price:.3f}, "
            f"current_stop_price={self.current_stop_price:.3f}, "
            f"current_price={self.current_price:.3f}, "
            f"current_qty={self.current_qty:.3f}, "
            f"current_absolute_profit={self.current_absolute_profit:.3f}, "
            f"current_profit_in_r={self.current_profit_in_r:.3f}, "
            f"trading_fees={self.trading_fees:.3f}, "
            f"margin_fees={self.margin_fees:.3f}, "
            f"risk_per_share={self.risk_per_share:.3f}, "
            f"initial_risk={self.initial_risk:.3f}, "
            f"peak_absolute_profit={self.peak_absolute_profit:.3f}, "
            f"peak_profit_in_r={self.peak_profit_in_r:.3f}, "
            f"peak_profit_datetime={self.peak_profit_datetime.isoformat()}, "
            f"exit_datetime={self.exit_datetime.isoformat() if self.exit_datetime else None}, "
            f"exit_price={self.avg_exit_price:.3f}, "
            f"absolute_profit={self.absolute_profit:.3f}, "
            f"profit_in_r={self.profit_in_r:.3f}"
            f")"
        )

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Leg):
            return NotImplemented

        return (
            self.campaign_id == other.campaign_id
            and self.leg_id == other.leg_id
            and self.leg_number == other.leg_number
            and self.ticker == other.ticker
            and self.sector == other.sector
            and self.trade_type == other.trade_type
            and self.order_datetime == other.order_datetime
            and self.order_price == other.order_price
            and self.order_qty == other.order_qty
            and self.fill_datetime == other.fill_datetime
            and self.fill_price == other.fill_price
            and self.fill_qty == other.fill_qty
            and self.current_qty == other.current_qty
            and self.risk_per_share == other.risk_per_share
            and self.initial_risk == other.initial_risk
            and self.trading_fees == other.trading_fees
            and self.margin_fees == other.margin_fees
            and self.initial_stop_price == other.initial_stop_price
            and self.is_open == other.is_open
            and self.current_stop_price == other.current_stop_price
            and self.current_price == other.current_price
            and self.current_absolute_profit == other.current_absolute_profit
            and self.current_profit_in_r == other.current_profit_in_r
            and self.peak_absolute_profit == other.peak_absolute_profit
            and self.peak_profit_in_r == other.peak_profit_in_r
            and self.peak_profit_datetime == other.peak_profit_datetime
            and self.exit_datetime == other.exit_datetime
            and self.avg_exit_price == other.avg_exit_price
            and self.absolute_profit == other.absolute_profit
            and self.profit_in_r == other.profit_in_r
        )
