"""Composition root: select concrete adapters and processing strategies here only."""

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path

from application.ports import DatasetRepository, TableCatalog
from application.processing import ProcessingStyle
from application.runtime import ApplicationRuntime
from functional import analysis as functional_analysis
from functional import missing_values as functional_missing
from functional import transform as functional_transform
from functional.complexity import COMPLEXITY as functional_complexity
from functional.pipeline import run_pipeline as functional_pipeline
from functional.standardization import standardize_dataset as functional_standardize
from imperative import analysis as imperative_analysis
from imperative import missing_values as imperative_missing
from imperative import transform as imperative_transform
from imperative.complexity import COMPLEXITY as imperative_complexity
from imperative.pipeline import run_pipeline as imperative_pipeline
from imperative.standardization import standardize_dataset as imperative_standardize
from infrastructure.repositories import (
    CsvRepository,
    JsonRepository,
    SQLiteRepository,
    SQLiteTableCatalog,
)

RepositoryBuilder = Callable[[Path, str | None], DatasetRepository]
CatalogBuilder = Callable[[Path], TableCatalog]


@dataclass(frozen=True)
class FormatRegistration:
    name: str
    extensions: tuple[str, ...]
    repository: RepositoryBuilder
    catalog: CatalogBuilder | None = None


_FORMATS: dict[str, FormatRegistration] = {}
_EXTENSIONS: dict[str, str] = {}
_PROCESSORS: dict[str, ProcessingStyle] = {}


def register_format(
    name: str,
    extensions: Iterable[str],
    repository: RepositoryBuilder,
    catalog: CatalogBuilder | None = None,
) -> None:
    """Register a dataset storage format (and optional multi-table catalog) in one place."""
    normalized_name = name.strip().lower()
    normalized_exts = tuple(ext.lower() for ext in extensions)
    if not normalized_name or not normalized_exts:
        raise ValueError("Format registration requires a name and at least one file extension.")
    _FORMATS[normalized_name] = FormatRegistration(
        name=normalized_name,
        extensions=normalized_exts,
        repository=repository,
        catalog=catalog,
    )
    for ext in normalized_exts:
        _EXTENSIONS[ext] = normalized_name


def register_processing_style(name: str, style: ProcessingStyle) -> None:
    """Register a processing paradigm strategy."""
    _PROCESSORS[name] = style


register_format("csv", (".csv",), lambda path, table: CsvRepository(path))
register_format("json", (".json",), lambda path, table: JsonRepository(path))
register_format(
    "sqlite",
    (".db", ".sqlite", ".sqlite3"),
    lambda path, table: SQLiteRepository(path, table),
    catalog=SQLiteTableCatalog,
)

register_processing_style(
    "functional",
    ProcessingStyle(
        functional_pipeline,
        functional_missing,
        functional_standardize,
        functional_transform,
        functional_analysis,
        functional_complexity,
    ),
)
register_processing_style(
    "imperative",
    ProcessingStyle(
        imperative_pipeline,
        imperative_missing,
        imperative_standardize,
        imperative_transform,
        imperative_analysis,
        imperative_complexity,
    ),
)


def supported_formats() -> tuple[str, ...]:
    return tuple(_FORMATS)


def detect_format(path: Path) -> str:
    path = Path(path)
    try:
        return _EXTENSIONS[path.suffix.lower()]
    except KeyError:
        raise ValueError(f"Unsupported dataset extension: {path.suffix or 'none'}") from None


def create_repository(path: Path, table: str | None = None) -> DatasetRepository:
    path = Path(path)
    return _FORMATS[detect_format(path)].repository(path, table)


def find_table_catalog(path: Path) -> TableCatalog | None:
    path = Path(path)
    catalog_builder = _FORMATS[detect_format(path)].catalog
    return catalog_builder(path) if catalog_builder is not None else None


def create_table_catalog(path: Path) -> TableCatalog:
    catalog = find_table_catalog(path)
    if catalog is None:
        raise ValueError(f"Table selection is not supported for {detect_format(path).upper()}.")
    return catalog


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
        catalogs=find_table_catalog,
        detect_format=detect_format,
        supported_formats=supported_formats(),
    )
