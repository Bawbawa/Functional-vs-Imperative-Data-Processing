"""JSON persistence, preserving the existing column-oriented export format."""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from application.ports import StorageError


@dataclass(frozen=True)
class JsonRepository:
    path: Path

    def read(self) -> pd.DataFrame:
        try:
            return pd.read_json(self.path, encoding="utf-8")
        except (OSError, ValueError) as error:
            raise StorageError(f"Cannot read JSON {self.path}: {error}") from error

    def write(self, dataset: pd.DataFrame) -> Path:
        try:
            dataset.to_json(self.path, orient="columns", indent=4)
        except (OSError, ValueError) as error:
            raise StorageError(f"Cannot write JSON {self.path}: {error}") from error
        return self.path
