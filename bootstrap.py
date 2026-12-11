"""Composition root: select concrete adapters and processing strategies here only."""

from pathlib import Path
from typing import Callable

from application.ports import DatasetRepository, TableCatalog
from application.processing import ProcessingStyle
from application.runtime import ApplicationRuntime
from functional import analysis as functional_analysis
from functional import missing_values as functional_missing
from functional import transform as functional_transform
from functional.pipeline import run_pipeline as functional_pipeline
from functional.standardization import standardize_dataset as functional_standardize
from imperative import analysis as imperative_analysis
from imperative import missing_values as imperative_missing
from imperative import transform as imperative_transform
from imperative.pipeline import run_pipeline as imperative_pipeline
from imperative.standardization import standardize_dataset as imperative_standardize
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


_PROCESSORS = {
    "functional": ProcessingStyle(
        functional_pipeline,
        functional_missing,
        functional_standardize,
        functional_transform,
        functional_analysis,
    ),
    "imperative": ProcessingStyle(
        imperative_pipeline,
        imperative_missing,
        imperative_standardize,
        imperative_transform,
        imperative_analysis,
    ),
}


def create_processing_style(name: str) -> ProcessingStyle:
    try:
        return _PROCESSORS[name]
    except KeyError:
        raise ValueError(f"Unknown processing style: {name}") from None


def create_runtime(name: str) -> ApplicationRuntime:
    return ApplicationRuntime(
        name=name,
        processing=create_processing_style(name),
        repositories=create_repository,
        catalogs=create_table_catalog,
        detect_format=detect_format,
    )
