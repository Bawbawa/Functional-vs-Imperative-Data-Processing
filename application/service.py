"""Application use cases coordinating caller-supplied storage and processing ports."""

from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pandas as pd

from common.validation import validate_pipeline_spec

from .contracts import PipelineResult
from .ports import DatasetReader, DatasetWriter, ProcessingPipeline, TableCatalog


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


def process_dataset(
    reader: DatasetReader, pipeline: ProcessingPipeline, spec: Mapping[str, Any]
) -> PipelineResult:
    """Validate specification, load dataset from reader port, and run injected pipeline."""
    validate_pipeline_spec(spec)
    return pipeline(reader.read(), spec)
