"""Capabilities needed by presentation, independent of either processing implementation."""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Protocol, TypedDict, runtime_checkable

import pandas as pd

from .contracts import ColumnSummary, MissingColumnsByType, MissingValueReport
from .ports import ProcessingPipeline


@runtime_checkable
class MissingValues(Protocol):
    def analyze_missing_values(self, dataset: pd.DataFrame, /) -> MissingValueReport: ...
    def get_missing_columns_by_type(self, dataset: pd.DataFrame, /) -> MissingColumnsByType: ...
    def build_global_configuration(
        self, columns: Mapping[str, Any], strategies: Mapping[str, Any], /
    ) -> dict[Any, dict[str, Any]]: ...
    def build_column_configurations(
        self, strategies: Mapping[Any, Any], /
    ) -> dict[Any, dict[str, Any]]: ...
    def apply_global_action(self, dataset: pd.DataFrame, action: str, /) -> pd.DataFrame: ...
    def apply_column_strategies(
        self, dataset: pd.DataFrame, strategies: Mapping[Any, Any], /
    ) -> pd.DataFrame: ...


@runtime_checkable
class Transformations(Protocol):
    def parse_condition_value(self, series: pd.Series, value: Any, /) -> Any: ...
    def is_numeric_column(self, series: pd.Series, /) -> bool: ...
    def filter_rows(
        self, dataset: pd.DataFrame, conditions: Sequence[Mapping[str, Any]], /
    ) -> pd.DataFrame: ...
    def aggregate(
        self, dataset: pd.DataFrame, group_by: str, column: str, function: str, /
    ) -> pd.DataFrame: ...
    def compute_columns(
        self, dataset: pd.DataFrame, specs: Sequence[Mapping[str, Any]], /
    ) -> pd.DataFrame: ...
    def transform_dataset(
        self, dataset: pd.DataFrame, spec: Mapping[str, Any], /
    ) -> tuple[pd.DataFrame, pd.DataFrame | None]: ...


@runtime_checkable
class Analysis(Protocol):
    def summarize(
        self, dataset: pd.DataFrame, columns: Sequence[str], /
    ) -> dict[str, ColumnSummary]: ...
    def correlation(self, dataset: pd.DataFrame, left: str, right: str, /) -> float | None: ...
    def trend(
        self, dataset: pd.DataFrame, date: str, column: str, frequency: str = "M"
    ) -> pd.DataFrame: ...


class StageComplexity(TypedDict):
    """How one pipeline stage is implemented and what it costs, per paradigm.

    Symbols: n rows, m columns, k filter conditions, f filled columns, c computed
    columns, g groups, s statistics columns, p trend periods.
    """

    technique: str
    time: str
    space: str


@dataclass(frozen=True)
class ProcessingStyle:
    pipeline: ProcessingPipeline
    missing: MissingValues
    standardize: Callable[[pd.DataFrame], pd.DataFrame]
    transform: Transformations
    analysis: Analysis
    complexity: Mapping[str, StageComplexity] = field(default_factory=dict)
