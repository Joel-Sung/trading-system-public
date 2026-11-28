from datetime import datetime

from broker.broker_service import BrokerService
from common.types.market import MarketBarPeriod
from common.util.logger_util import Logger, LogLevel
from portfolio.portfolio import Portfolio
from storage.storage_service import StorageService
from strategy.base_strategy import BaseStrategy
from trading.handlers.align_data_handler import AlignDataHandler
from trading.handlers.broker_data_handler import BrokerDataHandler
from trading.handlers.portfolio_state_handler import PortfolioStateHandler
from trading.handlers.position_manager import PositionManager


class TradingEngine:
    def __init__(
        self,
        broker_service: BrokerService,
        strategy: BaseStrategy,
        storage_service: StorageService,
        logger: Logger,
        period: MarketBarPeriod = MarketBarPeriod.DAY,
    ):
        self.broker_service = broker_service
        self.strategy = strategy
        self.period = period
        self.storage_service = storage_service
        self.logger = logger
        self.align_data_handler = AlignDataHandler(
            strategy=strategy,
            broker_service=broker_service,
            logger=logger,
        )
        self.position_manager = PositionManager(
            strategy=strategy,
            broker=broker_service.broker,
            logger=logger,
        )
        self.broker_data_handler = BrokerDataHandler(
            broker_service=broker_service,
            strategy=strategy,
            period=period,
        )
        self.portfolio_state_handler = PortfolioStateHandler(
            align_data_handler=self.align_data_handler,
        )

    def run(self, dt: datetime | None = None) -> Portfolio:
        if dt is None:
            dt = datetime.now()

        assets, positions, orders, bars = self.broker_data_handler.get_broker_data(dt)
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

        portfolio = self.portfolio_state_handler.align(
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

        system_orders = self.position_manager.create_system_orders(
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

        self.storage_service.save_portfolio(portfolio)
        self.logger.log(
            source="TradingEngine",
            log_datetime=dt,
            log_level=LogLevel.INFO,
            message="Saved portfolio",
            additional_info={"portfolio": portfolio},
        )

        return portfolio
