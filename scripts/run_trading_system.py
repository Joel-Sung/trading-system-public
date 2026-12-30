import argparse
import logging
import os
import traceback
from datetime import datetime
from pathlib import Path

from broker.broker_service import BrokerService
from broker.client.tiger_client import TigerClient
from common.types.exception import MyValueError
from common.types.ticker import Ticker
from common.util.datetime_util import format_dt, get_current_dt
from common.util.logger_util import Logger, LogLevel
from dotenv import load_dotenv
from mail.client.email_client import EmailClientType
from mail.client.email_factory import EmailFactory
from mail.email_service import EmailService
from storage.client.storage_client import ClientType
from storage.client.storage_factory import StorageFactory
from storage.storage_service import StorageService
from strategy.base_strategy import BaseStrategy
from strategy.example_strategy import ExampleStrategy
from trading.trading_engine import TradingEngine

STRATEGIES: dict[str, type[BaseStrategy]] = {
    "Example": ExampleStrategy,
}
TEST_TICKER_FILTER = [Ticker.AAPL]
PROJECT_ROOT = Path(__file__).resolve().parents[1]
REQUIRED_ENV_VARS = (
    "ENV",
    "TIGER_PRIVATE_KEY_PK1",
    "TIGER_ID",
    "TIGER_ACCOUNT",
    "AWS_S3_BUCKET",
    "AWS_EMAIL",
)


def resolve_strategy_name(raw: str) -> str | None:
    """Matches a strategy name (case-insensitive) or its list number."""
    raw = raw.strip()
    names = list(STRATEGIES)
    if raw.isdigit() and 1 <= int(raw) <= len(names):
        return names[int(raw) - 1]
    for name in names:
        if name.lower() == raw.lower():
            return name
    return None


def parse_strategy_name(raw: str) -> str:
    name = resolve_strategy_name(raw)
    if name is None:
        raise argparse.ArgumentTypeError(
            f"unknown strategy '{raw}' (choose from: {', '.join(STRATEGIES)})"
        )
    return name


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run the trading engine once on the latest bars."
    )
    parser.add_argument(
        "--strategy",
        type=parse_strategy_name,
        help="Strategy to run. Must be defined via the STRATEGY environment variable or --strategy.",
    )
    parser.add_argument(
        "--test",
        action="store_true",
        help="Test mode: only run the trading engine on AAPL.",
    )
    return parser.parse_args()


def check_required_env_vars(cli_strategy: str | None) -> None:
    """STRATEGY is only required when --strategy is not passed."""
    required = list(REQUIRED_ENV_VARS)
    if cli_strategy is None:
        required.append("STRATEGY")
    missing = [name for name in required if not os.environ.get(name, "").strip()]
    if missing:
        raise MyValueError(
            "Missing required environment variables.", missing=", ".join(missing)
        )


def build_trading_engine(
    args: argparse.Namespace, email_service: EmailService
) -> TradingEngine:
    strategy_name = args.strategy or resolve_strategy_name(os.environ["STRATEGY"])
    if strategy_name is None:
        raise MyValueError(
            "Unknown strategy in the STRATEGY environment variable.",
            strategy=os.environ["STRATEGY"],
            choices=", ".join(STRATEGIES),
        )
    strategy = STRATEGIES[strategy_name]()

    data_dir = PROJECT_ROOT / "data" / "trading"
    log_dir = PROJECT_ROOT / "logs"

    logger = Logger(
        system_name="trading",
        log_file_path=str(
            log_dir / f"trading.log.{format_dt(dt=get_current_dt())}.txt"
        ),
    )
    broker_service = BrokerService(
        TigerClient(
            private_key=os.environ["TIGER_PRIVATE_KEY_PK1"],
            tiger_id=os.environ["TIGER_ID"],
            account=os.environ["TIGER_ACCOUNT"],
        ),
        ticker_filter=TEST_TICKER_FILTER if args.test else None,
        logger=logger,
    )
    storage_service = StorageService(
        StorageFactory.create(
            ClientType.S3,
            local_dir=data_dir,
            s3_bucket=os.environ["AWS_S3_BUCKET"],
        ),
    )

    trading_engine = TradingEngine(
        broker_service=broker_service,
        strategy=strategy,
        storage_service=storage_service,
        email_service=email_service,
        logger=logger,
    )

    logger.log(
        source="run_trading_system",
        log_datetime=get_current_dt(),
        log_level=LogLevel.INFO,
        message="Initialized trading engine",
        additional_info={"strategy": strategy_name},
    )
    if args.test:
        logger.log(
            source="run_trading_system",
            log_datetime=get_current_dt(),
            log_level=LogLevel.INFO,
            message="Test mode enabled",
            additional_info={"tickers": ", ".join(TEST_TICKER_FILTER)},
        )

    return trading_engine


def main() -> None:
    load_dotenv(PROJECT_ROOT / ".env")
    args = parse_args()
    check_required_env_vars(args.strategy)

    email_service = EmailService(
        EmailFactory.create(EmailClientType.SES, dest_email=os.environ["AWS_EMAIL"])
    )
    try:
        trading_engine = build_trading_engine(args, email_service)
    except Exception:
        try:
            email_service.send_exception_report(
                "set up trading run", traceback.format_exc(), datetime.now()
            )
        except Exception:
            logging.getLogger(__name__).exception(
                "Failed to send exception email report"
            )
        raise

    # Outside the handler above: the engine already emails its own step failures.
    trading_engine.run()

    trading_engine.logger.log(
        source="run_trading_system",
        log_datetime=get_current_dt(),
        log_level=LogLevel.INFO,
        message="Trading engine run complete",
    )


if __name__ == "__main__":
    main()
