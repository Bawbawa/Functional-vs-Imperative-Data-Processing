"""Capabilities needed by presentation, independent of either processing implementation."""

from dataclasses import dataclass
from typing import Callable, Mapping, Protocol, Sequence

import pandas as pd

from .ports import ProcessingPipeline


class MissingValues(Protocol):
    def analyze_missing_values(self, dataset: pd.DataFrame, /) -> dict: ...
    def get_missing_columns_by_type(self, dataset: pd.DataFrame, /) -> dict: ...
    def build_global_configuration(self, columns: Mapping, strategies: Mapping, /) -> dict: ...
    def build_column_configurations(self, strategies: Mapping, /) -> dict: ...
    def apply_global_action(self, dataset: pd.DataFrame, action: str, /) -> pd.DataFrame: ...
    def apply_column_strategies(
        self, dataset: pd.DataFrame, strategies: Mapping, /
    ) -> pd.DataFrame: ...


class Transformations(Protocol):
    def parse_condition_value(self, series: pd.Series, value, /): ...
    def is_numeric_column(self, series: pd.Series, /) -> bool: ...
    def compute_columns(
        self, dataset: pd.DataFrame, specs: Sequence[Mapping], /
    ) -> pd.DataFrame: ...
    def transform_dataset(
        self, dataset: pd.DataFrame, spec: Mapping, /
    ) -> tuple[pd.DataFrame, pd.DataFrame | None]: ...


class Analysis(Protocol):
    def summarize(self, dataset: pd.DataFrame, columns: Sequence[str], /) -> dict: ...
    def correlation(self, dataset: pd.DataFrame, left: str, right: str, /) -> float | None: ...
    def trend(
        self, dataset: pd.DataFrame, date: str, column: str, frequency: str = "M", /
    ) -> pd.DataFrame: ...


@dataclass(frozen=True)
class ProcessingStyle:
    pipeline: ProcessingPipeline
    missing: MissingValues
    standardize: Callable[[pd.DataFrame], pd.DataFrame]
    transform: Transformations
    analysis: Analysis
