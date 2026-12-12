from abc import ABC, abstractmethod
from collections.abc import Callable
from datetime import datetime
from enum import StrEnum
from pathlib import Path
from typing import Any, TypeVar, overload

import pandas as pd
from common.types.exception import MyValueError

T = TypeVar("T")


class ClientType(StrEnum):
    S3 = "s3"
    LOCAL = "local"


class FileType(StrEnum):
    CSV = "csv"
    TXT = "txt"


class StorageClient(ABC):
    """
    Parent class of all storage clients. Children implement the basic storage
    calls for their backend; `create` builds the child matching a ClientType.
    """

    def __init__(self) -> None:
        pass

    @staticmethod
    def create(
        client_type: ClientType,
        local_dir: str | Path | None = None,
        s3_bucket: str | None = None,
    ) -> "StorageClient":
        # Imported here because the children import this module
        if client_type == ClientType.LOCAL:
            from storage.client.local_client import LocalClient

            if not local_dir:
                raise MyValueError(
                    "A data directory must be configured for local storage.",
                    local_dir=local_dir,
                )
            return LocalClient(data_dir=local_dir)

        if client_type == ClientType.S3:
            from storage.client.s3_client import S3Client

            if not s3_bucket:
                raise MyValueError(
                    "An S3 bucket must be configured for S3 storage.",
                    s3_bucket=s3_bucket,
                )
            return S3Client(s3_bucket=s3_bucket)

        raise NotImplementedError(f"Client type {client_type} is not implemented.")

    @abstractmethod
    def save_data(
        self, data: Any, file_name: str, file_type: FileType = FileType.CSV
    ) -> None: ...

    @overload
    def get_data(
        self,
        file_name: str,
        mapper: None = None,
        file_type: FileType = FileType.CSV,
    ) -> pd.DataFrame: ...

    @overload
    def get_data(
        self,
        file_name: str,
        mapper: Callable[[pd.Series], T],
        file_type: FileType = FileType.CSV,
    ) -> list[T]: ...

    @abstractmethod
    def does_data_exist(self, file_name: str) -> bool: ...

    @abstractmethod
    def backup_data(
        self, file_name: str, timestamp: datetime | None = None
    ) -> None: ...
