import argparse
import os
from pathlib import Path

from broker.broker_service import BrokerService
from broker.client.tiger_client import TigerClient
from common.types.ticker import Ticker
from common.util.datetime_util import format_dt, get_current_dt
from common.util.logger_util import Logger
from dotenv import load_dotenv
from mail.client.email_client import EmailClient, EmailClientType
from mail.email_service import EmailService
from storage.client.storage_client import ClientType, StorageClient
from storage.storage_service import StorageService
from strategy.base_strategy import BaseStrategy
from strategy.example_strategy import ExampleStrategy
from trading.trading_engine import TradingEngine

STRATEGIES: dict[str, type[BaseStrategy]] = {
    "Example": ExampleStrategy,
}
DIVIDER = "=" * 75
TEST_TICKER_FILTER = [Ticker.AAPL]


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


def prompt_strategy_name() -> str:
    print(DIVIDER)
    print("Enter strategy option:")
    for i, name in enumerate(STRATEGIES, start=1):
        print(f"  [{i}] {name}")
    while True:
        name = resolve_strategy_name(input("Strategy number or name: "))
        if name is not None:
            return name
        print(f"Please enter a number between 1 and {len(STRATEGIES)} or a name.")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run the trading engine once on the latest bars."
    )
    parser.add_argument(
        "--strategy",
        type=parse_strategy_name,
        help=f"Strategy to run ({', '.join(STRATEGIES)}). Prompted if omitted.",
    )
    parser.add_argument(
        "--test",
        action="store_true",
        help="Test mode: only run the trading engine on AAPL.",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    strategy_name = args.strategy or prompt_strategy_name()
    strategy = STRATEGIES[strategy_name]()

    print(DIVIDER)
    print(f"Running trading engine with strategy: {strategy_name}")
    if args.test:
        print(f"Test mode: tickers limited to {', '.join(TEST_TICKER_FILTER)}")

    project_root = Path(__file__).resolve().parents[1]
    load_dotenv(project_root / ".env")
    data_dir = project_root / "data" / "trading"
    log_dir = project_root / "logs"

    logger = Logger(
        system_name="trading",
        log_file_path=str(
            log_dir / f"trading.log.{format_dt(dt=get_current_dt())}.txt"
        ),
    )
    broker_service = BrokerService(
        TigerClient(),
        ticker_filter=TEST_TICKER_FILTER if args.test else None,
        logger=logger,
    )
    storage_service = StorageService(
        StorageClient.create(
            ClientType.S3,
            local_dir=data_dir,
            s3_bucket=os.environ["AWS_S3_BUCKET"],
        ),
    )

    email_service = EmailService(
        EmailClient.create(EmailClientType.SES, dest_email=os.environ["AWS_EMAIL"]),
        logger=logger,
    )

    TradingEngine(
        broker_service=broker_service,
        strategy=strategy,
        storage_service=storage_service,
        email_service=email_service,
        logger=logger,
    ).run()

    print("Trading engine run complete.")
