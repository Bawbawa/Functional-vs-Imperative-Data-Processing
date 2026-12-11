"""Immutable dependencies assembled once at the executable boundary."""

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from .ports import DatasetRepository, TableCatalog
from .processing import ProcessingStyle


class RepositoryFactory(Protocol):
    def __call__(self, path: Path, table: str | None = None) -> DatasetRepository: ...


@dataclass(frozen=True)
class ApplicationRuntime:
    name: str
    processing: ProcessingStyle
    repositories: RepositoryFactory
    catalogs: Callable[[Path], TableCatalog | None]
    detect_format: Callable[[Path], str]
    supported_formats: tuple[str, ...] = ("csv", "json", "sqlite")
