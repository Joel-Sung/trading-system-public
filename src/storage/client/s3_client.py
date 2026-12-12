from collections.abc import Callable
from datetime import datetime
from io import BytesIO
from pathlib import PurePosixPath
from typing import Any

import boto3
import pandas as pd
from boto3.session import Session
from botocore.exceptions import ClientError
from common.util.datetime_util import format_dt
from storage.client.local_client import LocalClient
from storage.client.storage_client import (
    FileType,
    StorageClient,
    T,
)

MISSING_KEY_CODES = {"NoSuchKey", "404", "NotFound"}


class S3Client(StorageClient):
    def __init__(self, s3_bucket: str) -> None:
        super().__init__()
        self.bucket = s3_bucket
        self.client: Session.client = boto3.client("s3")

    def save_data(
        self, data: Any, file_name: str, file_type: FileType = FileType.CSV
    ) -> None:
        if file_type == FileType.CSV:
            body = (
                LocalClient.to_dataframe(data)
                .to_csv(index=False, lineterminator="\n")
                .encode("utf-8")
            )
            content_type = "text/csv; charset=utf-8"
        elif file_type == FileType.TXT:
            body = data.encode("utf-8")
            content_type = "text/plain; charset=utf-8"
        else:
            raise NotImplementedError(
                f"Saving for file type {file_type} is not implemented."
            )
        self.client.put_object(
            Bucket=self.bucket, Key=file_name, Body=body, ContentType=content_type
        )

    def get_data(
        self,
        file_name: str,
        mapper: Callable[[pd.Series], T] | None = None,
        file_type: FileType = FileType.CSV,
    ) -> list[T] | pd.DataFrame:
        if file_type != FileType.CSV:
            raise NotImplementedError(
                f"Loading for file type {file_type} is not implemented."
            )
        df = self._read_csv(file_name)
        if mapper is None:
            return pd.DataFrame() if df is None else df
        if df is None:
            return []
        return [mapper(row) for _, row in df.iterrows()]

    def does_data_exist(self, file_name: str) -> bool:
        try:
            self.client.head_object(Bucket=self.bucket, Key=file_name)
        except ClientError as error:
            if error.response["Error"]["Code"] in MISSING_KEY_CODES:
                return False
            raise
        return True

    def backup_data(self, file_name: str, timestamp: datetime | None = None) -> None:
        src = PurePosixPath(file_name)
        self.client.copy_object(
            Bucket=self.bucket,
            CopySource={"Bucket": self.bucket, "Key": file_name},
            Key=f"backup/{format_dt(timestamp)}_{src.stem}_{src.suffix}",
        )

    def __str__(self) -> str:
        return f"S3 Client ({self.bucket})"

    def _read_csv(self, key: str) -> pd.DataFrame | None:
        """Returns None if the object does not exist or is empty."""
        try:
            response = self.client.get_object(Bucket=self.bucket, Key=key)
        except ClientError as error:
            if error.response["Error"]["Code"] == "NoSuchKey":
                return None
            raise

        body = response["Body"]
        try:
            return LocalClient.read_csv(BytesIO(body.read()))
        finally:
            body.close()
