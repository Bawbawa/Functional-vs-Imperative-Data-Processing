"""Small structural interfaces: implementations need no shared base class."""

from collections.abc import Mapping
from pathlib import Path
from typing import Any, Protocol, runtime_checkable

import pandas as pd

from .contracts import PipelineResult


class StorageError(Exception):
    """A dataset could not be read or written by its storage adapter."""


class InvalidStorageTargetError(StorageError, ValueError):
    """A storage adapter was configured with an invalid target (e.g. missing table name)."""


@runtime_checkable
class DatasetReader(Protocol):
    def read(self) -> pd.DataFrame: ...


@runtime_checkable
class DatasetWriter(Protocol):
    def write(self, dataset: pd.DataFrame) -> Path: ...


@runtime_checkable
class DatasetRepository(DatasetReader, DatasetWriter, Protocol):
    """Combined contract for formats that support both operations."""


@runtime_checkable
class TableCatalog(Protocol):
    def list_tables(self) -> list[str]: ...


@runtime_checkable
class ChartWriter(Protocol):
    def __call__(
        self,
        dataset: pd.DataFrame,
        x: str,
        y: str,
        path: Path | str,
        kind: str = "bar",
    ) -> Path: ...


@runtime_checkable
class ProcessingPipeline(Protocol):
    def __call__(self, dataset: pd.DataFrame, spec: Mapping[str, Any]) -> PipelineResult: ...
