from io import BytesIO
from pathlib import Path
from typing import Any

import pandas as pd
from common.util.dict_util import flatten_dict


class CsvClient:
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

    def write(self, data: Any, path: Path) -> None:
        self.to_dataframe(data).to_csv(path, index=False)

    @staticmethod
    def read(source: Path | BytesIO) -> pd.DataFrame | None:
        """Returns None if the file does not exist or is empty."""
        if isinstance(source, Path) and not source.exists():
            return None
        try:
            return pd.read_csv(source)
        except pd.errors.EmptyDataError:
            return None
