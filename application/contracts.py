"""Explicit structural data contracts shared across processing, application, and UI layers."""

from typing import Any, TypedDict

import pandas as pd


class ColumnSummary(TypedDict):
    count: int
    mean: float | None
    median: float | None
    variance: float | None
    std_dev: float | None
    min: float | None
    p25: float | None
    p75: float | None
    max: float | None


class QualityReport(TypedDict):
    input_rows: int
    output_rows: int
    missing_before: int
    missing_after: int


class BatchReport(TypedDict):
    summary: dict[str, ColumnSummary]
    correlation: float | None
    quality: QualityReport


class PipelineResult(TypedDict):
    data: pd.DataFrame
    aggregation: pd.DataFrame | None
    summary: dict[str, ColumnSummary]
    correlation: float | None
    trend: pd.DataFrame | None
    quality: QualityReport


class MissingValueReport(TypedDict):
    total_missing: int
    missing_per_column: dict[Any, int]
    missing_percentage: dict[Any, float]


class MissingColumnsByType(TypedDict):
    numerical: tuple[Any, ...]
    categorical: tuple[Any, ...]
