"""CSV persistence; no processing or presentation logic."""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from application.ports import StorageError


@dataclass(frozen=True)
class CsvRepository:
    path: Path

    def read(self) -> pd.DataFrame:
        try:
            return pd.read_csv(self.path, encoding="utf-8")
        except (OSError, ValueError) as error:
            raise StorageError(f"Cannot read CSV {self.path}: {error}") from error

    def write(self, dataset: pd.DataFrame) -> Path:
        try:
            dataset.to_csv(self.path, index=False, encoding="utf-8")
        except (OSError, ValueError) as error:
            raise StorageError(f"Cannot write CSV {self.path}: {error}") from error
        return self.path
