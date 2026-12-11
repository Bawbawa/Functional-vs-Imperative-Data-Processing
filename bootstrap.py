"""Composition root: select concrete adapters and processing strategies here only."""

from dataclasses import dataclass
from importlib import import_module
from pathlib import Path
from types import ModuleType
from typing import Callable

from application.ports import DatasetRepository, ProcessingPipeline, TableCatalog
from infrastructure.repositories import CsvRepository, JsonRepository, SQLiteRepository

RepositoryFactory = Callable[[Path, str | None], DatasetRepository]
_REPOSITORIES: dict[str, RepositoryFactory] = {
    "csv": lambda path, table: CsvRepository(path),
    "json": lambda path, table: JsonRepository(path),
    "sqlite": lambda path, table: SQLiteRepository(path, table),
}
_EXTENSIONS = {
    ".csv": "csv",
    ".json": "json",
    ".db": "sqlite",
    ".sqlite": "sqlite",
    ".sqlite3": "sqlite",
}


def detect_format(path: Path) -> str:
    try:
        return _EXTENSIONS[path.suffix.lower()]
    except KeyError:
        raise ValueError(f"Unsupported dataset extension: {path.suffix or 'none'}") from None


def create_repository(path: Path, table: str | None = None) -> DatasetRepository:
    path = Path(path)
    return _REPOSITORIES[detect_format(path)](path, table)


def create_table_catalog(path: Path) -> TableCatalog:
    if detect_format(path) != "sqlite":
        raise ValueError("Table selection is supported only for SQLite.")
    return SQLiteRepository(path)


@dataclass(frozen=True)
class ProcessingStyle:
    pipeline: ProcessingPipeline
    missing: ModuleType
    standardization: ModuleType
    transform: ModuleType
    analysis: ModuleType


def create_processing_style(name: str) -> ProcessingStyle:
    if name not in ("functional", "imperative"):
        raise ValueError(f"Unknown processing style: {name}")
    return ProcessingStyle(
        pipeline=import_module(f"{name}.pipeline").run_pipeline,
        missing=import_module(f"{name}.missing_values"),
        standardization=import_module(f"{name}.standardization"),
        transform=import_module(f"{name}.transform"),
        analysis=import_module(f"{name}.analysis"),
    )
