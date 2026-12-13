from datetime import datetime

from broker.broker_service import BrokerService
from common.types.market import MarketBarPeriod
from common.util.logger_util import Logger, LogLevel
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
    ):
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

    def run(self, dt: datetime | None = None) -> Portfolio:
        if dt is None:
            dt = datetime.now()

        assets, positions, orders, bars = self.broker_handler.get_broker_data(dt)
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

        self.broker_service.place_orders(system_orders)
        self.logger.log(
            source="TradingEngine",
            log_datetime=dt,
            log_level=LogLevel.INFO,
            message="Placed system orders",
            additional_info={"system orders count": len(system_orders)},
        )

        self.storage_service.backup_portfolio(dt)
        self.logger.log(
            source="TradingEngine",
            log_datetime=dt,
            log_level=LogLevel.INFO,
            message="Backed up portfolio",
        )

        self.storage_service.save_portfolio(portfolio)
        self.logger.log(
            source="TradingEngine",
            log_datetime=dt,
            log_level=LogLevel.INFO,
            message="Saved portfolio",
            additional_info={"portfolio": portfolio},
        )

        self.email_service.send_email_report(system_orders, dt)
        self.logger.log(
            source="EmailService",
            log_datetime=dt,
            log_level=LogLevel.INFO,
            message="Sent email report",
            additional_info={"system orders count": len(system_orders)},
        )

        return portfolio
