from pathlib import Path

from broker.broker_service import BrokerService
from broker.client.tiger_client import TigerClient
from common.types.ticker import Ticker
from common.util.datetime_util import format_dt, get_current_dt
from common.util.logger_util import Logger, LogLevel
from mail.email_service import EmailService
from storage.client.storage_client import ClientType
from storage.client.storage_factory import StorageFactory
from storage.storage_service import StorageService
from strategy.base_strategy import BaseStrategy
from trading.trading_engine import TradingEngine

TEST_TICKER_FILTER = [Ticker.AAPL]


class TradingEngineFactory:
    @staticmethod
    def create(
        strategy: BaseStrategy,
        email_service: EmailService,
        tiger_private_key: str,
        tiger_id: str,
        tiger_account: str,
        s3_bucket: str,
        data_dir: str | Path,
        log_dir: str | Path,
        test_mode: bool = False,
    ) -> TradingEngine:
        """Test mode limits the engine to TEST_TICKER_FILTER and places no orders."""
        logger = Logger(
            system_name="trading",
            log_file_path=str(
                Path(log_dir) / f"trading.log.{format_dt(dt=get_current_dt())}.txt"
            ),
        )
        broker_service = BrokerService(
            TigerClient(
                private_key=tiger_private_key,
                tiger_id=tiger_id,
                account=tiger_account,
            ),
            ticker_filter=TEST_TICKER_FILTER if test_mode else None,
            logger=logger,
        )
        storage_service = StorageService(
            StorageFactory.create(
                ClientType.S3,
                local_dir=data_dir,
                s3_bucket=s3_bucket,
            ),
        )

        trading_engine = TradingEngine(
            broker_service=broker_service,
            strategy=strategy,
            storage_service=storage_service,
            email_service=email_service,
            logger=logger,
            test_mode=test_mode,
        )

        logger.log(
            source="TradingEngineFactory",
            log_datetime=get_current_dt(),
            log_level=LogLevel.INFO,
            message="Initialized trading engine",
            additional_info={"strategy": type(strategy).__name__},
        )
        if test_mode:
            logger.log(
                source="TradingEngineFactory",
                log_datetime=get_current_dt(),
                log_level=LogLevel.INFO,
                message="Test mode enabled",
                additional_info={"tickers": ", ".join(TEST_TICKER_FILTER)},
            )

        return trading_engine
