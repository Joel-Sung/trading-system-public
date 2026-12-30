import os
from pathlib import Path

import pandas as pd
from broker.broker_service import BrokerService
from broker.client.broker_client import BrokerClient
from broker.client.tiger_client import TigerClient
from common.types.market import MarketBarPeriod
from common.types.ticker import Ticker
from dotenv import load_dotenv
from storage.client.storage_client import ClientType
from storage.client.storage_factory import StorageFactory


def retrieve_ticker_historical_data(
    broker: BrokerClient, ticker: Ticker
) -> pd.DataFrame:
    data: pd.DataFrame = BrokerService(broker).get_market_data(
        ticker=ticker, lookback_period=None, period=MarketBarPeriod.DAY
    )

    return data


def retrieve_historical_data(
    broker: BrokerClient, storage_client: StorageClient, overwrite: bool = False
) -> int:
    # start_date = datetime(2005, 1, 1, tzinfo=ZoneInfo("Asia/Singapore"))

    for ticker in list(Ticker):
        # if ticker != Ticker.MRVL and ticker != Ticker.FXF:
        #     continue
        if ticker not in (Ticker.EQIX, Ticker.KLAC, Ticker.MRVL, Ticker.FXF):
            continue

        raw_file_name = f"raw/{broker.get_name()}/{ticker}.csv"
        ticker_df_exists = storage_client.does_data_exist(raw_file_name)

        if ticker_df_exists and not overwrite:
            print(f"Ticker {ticker} data exists, skipping...")
            continue

        if ticker_df_exists and overwrite:
            print(f"Ticker {ticker} data exists, overwriting...")

        ticker_data_df = retrieve_ticker_historical_data(broker=broker, ticker=ticker)

        storage_client.save_data(ticker_data_df, raw_file_name)

    return 0


if __name__ == "__main__":
    data_dir = Path(__file__).resolve().parents[1] / "src" / "data"
    storage_client = StorageFactory.create(ClientType.LOCAL, local_dir=data_dir)
    load_dotenv(Path(__file__).resolve().parents[1] / ".env")
    broker = TigerClient(
        private_key=os.environ["TIGER_PRIVATE_KEY_PK1"],
        tiger_id=os.environ["TIGER_ID"],
        account=os.environ["TIGER_ACCOUNT"],
    )

    overwrite = False
    # overwrite = True
    retrieve_historical_data(
        broker=broker, storage_client=storage_client, overwrite=overwrite
    )
