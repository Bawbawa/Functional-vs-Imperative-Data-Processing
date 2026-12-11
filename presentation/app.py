"""Interactive shell shared by both paradigms; processing stays in separate modules."""

import sys
from pathlib import Path

import pandas as pd

from application.ports import StorageError
from application.processing import MissingValues, ProcessingStyle, Transformations
from application.runtime import ApplicationRuntime
from application.service import list_tables, load_dataset, save_dataset

from . import prompts
from .interactive import analyze, offer_aggregation_chart
from .paths import build_output_path


def configure_missing(dataset: pd.DataFrame, missing: MissingValues) -> pd.DataFrame | None:
    while True:
        types = missing.get_missing_columns_by_type(dataset)
        if prompts.select_missing_strategy() == "global":
            action = prompts.select_global_action()
            if action != "fill":
                if prompts.confirm_configuration():
                    return missing.apply_global_action(dataset, action)
                if prompts.select_after_rejection() == "2":
                    return None
                continue
            configuration = missing.build_global_configuration(
                types, prompts.configure_global_strategies(types)
            )
        else:
            configuration = missing.build_column_configurations(prompts.configure_columns(types))
        prompts.display_configuration(configuration)
        if prompts.confirm_configuration():
            return missing.apply_column_strategies(dataset, configuration)
        if prompts.select_after_rejection() == "2":
            return None


def configure_transform(
    dataset: pd.DataFrame, transform: Transformations
) -> tuple[pd.DataFrame, pd.DataFrame | None]:
    while True:
        filters = prompts.configure_filters(dataset, transform.parse_condition_value)
        columns = prompts.configure_computed_columns(dataset, transform.is_numeric_column)
        preview = transform.compute_columns(dataset.copy(deep=True), columns)
        spec = {
            "filters": filters,
            "computed_columns": columns,
            "aggregation": prompts.configure_aggregation(preview, transform.is_numeric_column),
        }
        prompts.display_transformation_spec(spec)
        if prompts.confirm_transformation_spec():
            return transform.transform_dataset(dataset, spec)
        if not prompts.confirm_transformation():
            return dataset, None


def _select_and_load_source(
    runtime: ApplicationRuntime,
) -> tuple[Path, str | None, pd.DataFrame] | None:
    source = Path(prompts.get_dataset_path(runtime.supported_formats))
    detected_format = runtime.detect_format(source)
    if not prompts.confirm_format(detected_format):
        return None
    table = None
    catalog = runtime.catalogs(source)
    if catalog is not None:
        table = prompts.select_table(list_tables(catalog))
        if not prompts.confirm_table(table):
            return None
    dataset = load_dataset(runtime.repositories(source, table))
    print(dataset.head(10).to_string(index=False))
    if not prompts.confirm_dataset_contents():
        return None
    return source, table, dataset


def _prepare_and_clean_dataset(
    dataset: pd.DataFrame, style: ProcessingStyle
) -> pd.DataFrame | None:
    if prompts.confirm_standardization():
        dataset = style.standardize(dataset)
    report = style.missing.analyze_missing_values(dataset)
    print("Missing values:", report["missing_per_column"])
    if report["total_missing"]:
        return configure_missing(dataset, style.missing)
    return dataset


def _save_interactive_outputs(
    runtime: ApplicationRuntime,
    source: Path,
    table: str | None,
    dataset: pd.DataFrame,
    aggregated: pd.DataFrame | None,
) -> None:
    output = build_output_path(source)
    if prompts.confirm_save(output):
        print("Saved:", save_dataset(runtime.repositories(output, table), dataset))
    if aggregated is not None:
        agg_output = build_output_path(source, "aggregated")
        if prompts.confirm_save_aggregation(agg_output):
            agg_table = f"{table}_aggregated" if table else None
            print("Saved:", save_dataset(runtime.repositories(agg_output, agg_table), aggregated))


def interactive(runtime: ApplicationRuntime) -> None:
    style = runtime.processing
    while True:
        try:
            loaded = _select_and_load_source(runtime)
            if loaded is None:
                continue
            source, table, dataset = loaded
            cleaned = _prepare_and_clean_dataset(dataset, style)
            if cleaned is None:
                continue
            aggregated = None
            if prompts.confirm_transformation():
                cleaned, aggregated = configure_transform(cleaned, style.transform)
            print(cleaned.to_string(index=False))
            if aggregated is not None:
                print("\nAggregation:\n", aggregated.to_string(index=False))
                offer_aggregation_chart(aggregated)
            analyze(cleaned, style.analysis)
            _save_interactive_outputs(runtime, source, table, cleaned, aggregated)
            return
        except (OSError, ValueError, StorageError) as error:
            print(f"Error: {error}\nPlease try again.")


def main(runtime: ApplicationRuntime) -> None:
    if len(sys.argv) > 1:
        from .cli import main as run_cli

        run_cli(runtime)
    else:
        try:
            interactive(runtime)
        except (EOFError, KeyboardInterrupt):
            print("\nCancelled.")
