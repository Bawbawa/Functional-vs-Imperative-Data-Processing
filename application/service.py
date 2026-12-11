"""Application use cases coordinating caller-supplied storage and processing ports."""

from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pandas as pd

from common.validation import validate_pipeline_spec

from .contracts import PipelineResult
from .ports import DatasetReader, DatasetWriter, ProcessingPipeline, TableCatalog
from .processing import ProcessingStyle


def list_tables(catalog: TableCatalog) -> list[str]:
    """Return available tables from a catalog, rejecting empty multi-table sources."""
    tables = catalog.list_tables()
    if not tables:
        raise ValueError("The database has no tables.")
    return tables


def load_dataset(reader: DatasetReader) -> pd.DataFrame:
    """Read a dataset through its port and ensure it contains rows."""
    dataset = reader.read()
    if dataset.empty:
        raise ValueError("The dataset has no rows.")
    return dataset


def save_dataset(writer: DatasetWriter, dataset: pd.DataFrame) -> Path:
    """Persist a dataset through its writer port."""
    return writer.write(dataset)


def type_filter_values(
    spec: Mapping[str, Any],
    dataset: pd.DataFrame,
    style: ProcessingStyle,
    standardized: pd.DataFrame | None = None,
) -> dict[str, Any]:
    """Convert text filter values (from forms or JSON configs) to their column's type.

    "2026-01-10" against a date column becomes a Timestamp and "5" against a number
    column becomes 5.0, so both paradigms compare like with like. Columns are looked
    up as the pipeline will see them (after standardization, unless it is disabled).
    The specification must already be validated. Pass ``standardized`` when the
    standardized dataset is already at hand, to avoid standardizing it again.
    """
    if not spec.get("filters"):
        return dict(spec)
    if not spec.get("standardize", True):
        frame = dataset
    else:
        frame = standardized if standardized is not None else style.standardize(dataset)
    filters = []
    for condition in spec["filters"]:
        column, value = condition["column"], condition["value"]
        if isinstance(value, str) and isinstance(column, str) and column in frame.columns:
            try:
                value = style.transform.parse_condition_value(frame[column], value)
            except ValueError:
                raise ValueError(
                    f"Filter value {value!r} does not fit column '{column}'."
                ) from None
        filters.append({**condition, "value": value})
    return {**spec, "filters": filters}


def process_dataset(
    reader: DatasetReader,
    pipeline: ProcessingPipeline,
    spec: Mapping[str, Any],
    style: ProcessingStyle | None = None,
) -> PipelineResult:
    """Validate specification, load dataset from reader port, and run injected pipeline.

    When the processing style is given, text filter values are first typed to match
    their columns (see ``type_filter_values``).
    """
    validate_pipeline_spec(spec)
    dataset = reader.read()
    if style is not None:
        spec = type_filter_values(spec, dataset, style)
    return pipeline(dataset, spec)
