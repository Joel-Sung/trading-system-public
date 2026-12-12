import shutil
from collections.abc import Callable
from datetime import datetime
from io import BytesIO
from pathlib import Path
from typing import Any

import pandas as pd
from common.util.datetime_util import format_dt
from common.util.dict_util import flatten_dict
from storage.client.storage_client import (
    FileType,
    StorageClient,
    T,
)


class LocalClient(StorageClient):
    def __init__(self, data_dir: str | Path | None = None) -> None:
        super().__init__()
        if data_dir:
            self.data_dir = Path(data_dir)
        else:
            project_root = Path(__file__).resolve().parents[2]
            self.data_dir = project_root / "data"

    @staticmethod
    def to_dataframe(data: Any) -> pd.DataFrame:
        if isinstance(data, pd.DataFrame):
            return data

        items = data if isinstance(data, list) else [data]
        dicts = [
            flatten_dict(item.to_dict() if hasattr(item, "to_dict") else item.__dict__)
            for item in items
        ]
        return pd.DataFrame(dicts)

    @staticmethod
    def read_csv(source: Path | BytesIO) -> pd.DataFrame | None:
        """Returns None if the file does not exist or is empty."""
        if isinstance(source, Path) and not source.exists():
            return None
        try:
            return pd.read_csv(source)
        except pd.errors.EmptyDataError:
            return None

    def _get_path(self, *parts: str, create_dir: bool = True) -> Path:
        path = self.data_dir.joinpath(*parts)
        if create_dir:
            path.parent.mkdir(parents=True, exist_ok=True)
        return path

    def save_data(
        self, data: Any, file_name: str, file_type: FileType = FileType.CSV
    ) -> None:
        path = self._get_path(file_name)
        if file_type == FileType.CSV:
            self.to_dataframe(data).to_csv(path, index=False)
        elif file_type == FileType.TXT:
            with open(path, "w") as f:
                f.write(data)
        else:
            raise NotImplementedError(
                f"Saving for file type {file_type} is not implemented."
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
        df = self.read_csv(self._get_path(file_name, create_dir=False))
        if mapper is None:
            return pd.DataFrame() if df is None else df
        if df is None:
            return []
        return [mapper(row) for _, row in df.iterrows()]

    def does_data_exist(self, file_name: str) -> bool:
        return self._get_path(file_name, create_dir=False).exists()

    def backup_data(self, file_name: str, timestamp: datetime | None = None) -> None:
        src = self._get_path(file_name, create_dir=False)
        dest = self._get_path(
            "backup",
            f"{format_dt(timestamp)}_{src.stem}_{src.suffix}",
        )
        shutil.copy2(src, dest)

    def __str__(self) -> str:
        return f"Local Client ({self.data_dir})"
