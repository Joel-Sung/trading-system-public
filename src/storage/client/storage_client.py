from abc import ABC, abstractmethod
from collections.abc import Callable
from datetime import datetime
from enum import StrEnum
from typing import Any, TypeVar, overload

import pandas as pd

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
    calls for their backend.
    """

    def __init__(self) -> None:
        pass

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
