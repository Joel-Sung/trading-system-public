import logging
import traceback
from collections.abc import Generator
from contextlib import contextmanager
from datetime import datetime

from broker.broker_service import BrokerService
from common.types.exception import MyValueError
from common.types.market import MarketBarPeriod
from common.util.data_util import is_market_data_valid
from common.util.logger_util import Logger, LogLevel
from indicator.indicator_types import Indicator
from mail.email_service import EmailService
from portfolio.portfolio import Portfolio
from storage.storage_service import StorageService
from strategy.base_strategy import BaseStrategy
from trading.handlers.align.align_handler import AlignHandler
from trading.handlers.broker.broker_handler import BrokerHandler
from trading.handlers.orders.order_handler import OrderHandler


class TradingEngine:
    def __init__(
        self,
        broker_service: BrokerService,
        strategy: BaseStrategy,
        storage_service: StorageService,
        email_service: EmailService,
        logger: Logger,
        period: MarketBarPeriod = MarketBarPeriod.DAY,
        test_mode: bool = False,
    ):
        self.test_mode = test_mode
        self.broker_service = broker_service
        self.strategy = strategy
        self.period = period
        self.storage_service = storage_service
        self.email_service = email_service
        self.logger = logger
        self.broker_handler = BrokerHandler(
            broker_service=broker_service,
            strategy=strategy,
            period=period,
        )
        self.align_handler = AlignHandler(
            strategy=strategy,
            broker_service=broker_service,
            logger=logger,
        )
        self.order_handler = OrderHandler(
            strategy=strategy,
            broker=broker_service.broker,
            logger=logger,
        )

    @contextmanager
    def _step(self, step: str, dt: datetime) -> Generator[None, None, None]:
        try:
            yield
        except Exception:
            details = traceback.format_exc()
            try:
                self.logger.log(
                    source="TradingEngine",
                    log_datetime=dt,
                    log_level=LogLevel.ERROR,
                    message=f"Failed to {step}",
                    additional_info={"exception": details},
                )
            except Exception:
                logging.getLogger(__name__).exception(
                    "Failed to log trading step %s failure: %s", step, details
                )

            try:
                self.email_service.send_exception_report(step, details, dt)
            except Exception:
                report_details = traceback.format_exc()
                try:
                    self.logger.log(
                        source="TradingEngine",
                        log_datetime=dt,
                        log_level=LogLevel.ERROR,
                        message="Failed to send exception email report",
                        additional_info={"step": step, "exception": report_details},
                    )
                except Exception:
                    logging.getLogger(__name__).exception(
                        "Failed to log exception email failure for step %s: %s",
                        step,
                        report_details,
                    )
            raise

    def run(self, dt: datetime | None = None) -> Portfolio:
        if dt is None:
            dt = datetime.now()

        with self._step("retrieve broker data", dt):
            assets, positions, orders, bars = self.broker_handler.get_broker_data(dt)
            if not is_market_data_valid(bars):
                raise MyValueError(
                    "Market data is missing required columns",
                    columns=list(bars.columns),
                )

            self.logger.log(
                source="TradingEngine",
                log_datetime=dt,
                log_level=LogLevel.INFO,
                message="Retrieved broker data",
                additional_info={
                    "cash available for trading": assets.cash_available_for_trading,
                    "positions count": len(positions),
                    "orders count": len(orders),
                    "bars count": len(bars),
                },
            )

            for ticker, ticker_bars in bars.groupby(
                Indicator.TICKER, sort=False, dropna=False
            ):
                latest = ticker_bars.sort_values(
                    Indicator.DATETIME, kind="stable"
                ).iloc[-1]
                self.logger.log(
                    source="TradingEngine",
                    log_datetime=dt,
                    log_level=LogLevel.INFO,
                    message=(
                        f"Latest bar: ticker={ticker} "
                        f"open={latest[Indicator.OPEN]!r} "
                        f"high={latest[Indicator.HIGH]!r} "
                        f"low={latest[Indicator.LOW]!r} "
                        f"close={latest[Indicator.CLOSE]!r}"
                    ),
                )

        with self._step("prepare market data", dt):
            market_data = self.strategy.prepare_data(bars)
            self.logger.log(
                source="TradingEngine",
                log_datetime=dt,
                log_level=LogLevel.INFO,
                message="Prepared market data",
                additional_info={
                    "bars count": len(market_data),
                },
            )

        with self._step("retrieve portfolio", dt):
            portfolio = self.storage_service.get_portfolio()
            self.logger.log(
                source="TradingEngine",
                log_datetime=dt,
                log_level=LogLevel.INFO,
                message="Retrieved portfolio",
                additional_info={
                    "portfolio": portfolio,
                },
            )

        with self._step("align portfolio", dt):
            portfolio = self.align_handler.align(
                portfolio=portfolio,
                assets=assets,
                positions=positions,
                market_data=market_data,
            )
            self.logger.log(
                source="TradingEngine",
                log_datetime=dt,
                log_level=LogLevel.INFO,
                message="Aligned portfolio",
                additional_info={
                    "portfolio": portfolio,
                },
            )

        with self._step("create system orders", dt):
            system_orders = self.order_handler.create_system_orders(
                portfolio=portfolio, market_data=market_data
            )
            self.logger.log(
                source="TradingEngine",
                log_datetime=dt,
                log_level=LogLevel.INFO,
                message="Created system orders",
                additional_info={"system orders count": len(system_orders)},
            )

        with self._step("place system orders", dt):
            if self.test_mode:
                message = "Test mode: skipped placing system orders"
            else:
                self.broker_service.place_orders(system_orders)
                message = "Placed system orders"
            self.logger.log(
                source="TradingEngine",
                log_datetime=dt,
                log_level=LogLevel.INFO,
                message=message,
                additional_info={"system orders count": len(system_orders)},
            )

        with self._step("back up portfolio", dt):
            self.storage_service.backup_portfolio(dt)
            self.logger.log(
                source="TradingEngine",
                log_datetime=dt,
                log_level=LogLevel.INFO,
                message="Backed up portfolio",
            )

        with self._step("save portfolio", dt):
            self.storage_service.save_portfolio(portfolio)
            self.logger.log(
                source="TradingEngine",
                log_datetime=dt,
                log_level=LogLevel.INFO,
                message="Saved portfolio",
                additional_info={"portfolio": portfolio},
            )

        with self._step("send email report", dt):
            self.email_service.send_email_report(system_orders, dt)
            self.logger.log(
                source="EmailService",
                log_datetime=dt,
                log_level=LogLevel.INFO,
                message="Sent email report",
                additional_info={"system orders count": len(system_orders)},
            )

        return portfolio
