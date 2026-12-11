"""Small structural interfaces: implementations need no shared base class."""

from pathlib import Path
from typing import Any, Mapping, Protocol

import pandas as pd


class StorageError(Exception):
    """A dataset could not be read or written by its storage adapter."""


class DatasetReader(Protocol):
    def read(self) -> pd.DataFrame: ...


class DatasetWriter(Protocol):
    def write(self, dataset: pd.DataFrame) -> Path: ...


class DatasetRepository(DatasetReader, DatasetWriter, Protocol):
    """Combined contract for formats that support both operations."""


class TableCatalog(Protocol):
    def list_tables(self) -> list[str]: ...


class ProcessingPipeline(Protocol):
    def __call__(self, dataset: pd.DataFrame, spec: Mapping[str, Any]) -> dict: ...
