import shutil
from collections.abc import Callable
from datetime import datetime
from enum import StrEnum
from pathlib import Path
from typing import Any, TypeVar

import pandas as pd
from common.types.ticker import Ticker
from common.util.datetime_util import format_dt
from storage.client.csv_client import CsvClient
from storage.client.s3_client import S3Client

T = TypeVar("T")


class FileType(StrEnum):
    CSV = "csv"
    TXT = "txt"
    S3 = "s3"


class StorageClient:
    def __init__(
        self, data_dir: str | Path | None = None, s3_bucket: str | None = None
    ) -> None:
        self.s3_bucket = s3_bucket
        self.csv_client = CsvClient()
        self._s3_client: S3Client | None = None
        if data_dir:
            self.data_dir = Path(data_dir)
        else:
            project_root = Path(__file__).resolve().parents[2]
            self.data_dir = project_root / "data"

    def _get_path(self, *parts: str, create_dir: bool = True) -> Path:
        path = self.data_dir.joinpath(*parts)
        if create_dir:
            path.parent.mkdir(parents=True, exist_ok=True)
        return path

    def _write_txt(self, content: str, file_name: str) -> None:
        path = self._get_path(file_name)
        with open(path, "w") as f:
            f.write(content)

    def save(self, data: Any, file_name: str, file_type: FileType = FileType.CSV):
        if file_type == FileType.CSV:
            self.csv_client.write(data, self._get_path(file_name))
        elif file_type == FileType.TXT:
            self._write_txt(data, file_name)
        elif file_type == FileType.S3:
            self._get_s3_client().write_csv(data, file_name)
        else:
            raise NotImplementedError(
                f"Saving for file type {file_type} is not implemented."
            )

    def _get_s3_client(self) -> S3Client:
        if not self.s3_bucket:
            raise ValueError("An S3 bucket must be configured for S3 storage.")
        if self._s3_client is None:
            self._s3_client = S3Client(self.s3_bucket)
        return self._s3_client

    def load(
        self,
        file_name: str,
        mapper: Callable[[pd.Series], T],
        file_type: FileType = FileType.CSV,
    ) -> list[T]:
        if file_type == FileType.CSV:
            df = self.csv_client.read(self._get_path(file_name, create_dir=False))
        elif file_type == FileType.S3:
            df = self._get_s3_client().read_csv(file_name)
        else:
            raise NotImplementedError(
                f"Loading for file type {file_type} is not implemented."
            )
        if df is None:
            return []
        return [mapper(row) for _, row in df.iterrows()]

    def get_csv_data(self, *parts: str) -> pd.DataFrame:
        path = self._get_path(*parts, create_dir=False)
        return pd.read_csv(path)

    def save_raw_data(self, df: pd.DataFrame, ticker: Ticker, client: str):
        self.save(df, f"raw/{client}/{ticker}.csv")

    def does_raw_data_exist(self, ticker: Ticker, client: str) -> bool:
        path = self._get_path("raw", client, f"{ticker}.csv", create_dir=False)
        return path.exists()

    def backup(self, file_name: str, timestamp: datetime | None = None):
        src = self._get_path(file_name, create_dir=False)
        dest = self._get_path(
            "backup",
            f"{format_dt(timestamp)}_{src.stem}_{src.suffix}",
        )
        shutil.copy2(src, dest)

    def __str__(self):
        return f"TextClient ({self.data_dir})"
