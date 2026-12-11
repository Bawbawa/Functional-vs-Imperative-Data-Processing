"""Interactive shell shared by both paradigms; processing stays in separate modules."""

import sys
from pathlib import Path

from application.ports import StorageError
from bootstrap import (
    create_processing_style,
    create_repository,
    create_table_catalog,
    detect_format,
)

from . import prompts
from .interactive import analyze
from .paths import build_output_path


def configure_missing(dataset, missing):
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


def configure_transform(dataset, transform):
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


def interactive(paradigm):
    style = create_processing_style(paradigm)
    missing, standardization, transform = style.missing, style.standardization, style.transform
    while True:
        try:
            source = Path(prompts.get_dataset_path())
            format = detect_format(source)
            if not prompts.confirm_format(format):
                continue
            table = None
            if format == "sqlite":
                tables = create_table_catalog(source).list_tables()
                if not tables:
                    raise ValueError("The database has no tables.")
                table = prompts.select_sqlite_table(tables)
                if not prompts.confirm_table(table):
                    continue
            dataset = create_repository(source, table).read()
            if dataset.empty:
                raise ValueError("The dataset has no rows.")
            print(dataset.head(10).to_string(index=False))
            if not prompts.confirm_dataset_contents():
                continue
            if prompts.confirm_standardization():
                dataset = standardization.standardize_dataset(dataset)
            report = missing.analyze_missing_values(dataset)
            print("Missing values:", report["missing_per_column"])
            if report["total_missing"]:
                dataset = configure_missing(dataset, missing)
                if dataset is None:
                    continue
            aggregated = None
            if prompts.confirm_transformation():
                dataset, aggregated = configure_transform(dataset, transform)
            print(dataset.to_string(index=False))
            if aggregated is not None:
                print("\nAggregation:\n", aggregated.to_string(index=False))
            analyze(dataset, style.analysis)
            output = build_output_path(source)
            if prompts.confirm_save(output):
                print("Saved:", create_repository(output, table).write(dataset))
            if aggregated is not None:
                output = build_output_path(source, "aggregated")
                if prompts.confirm_save_aggregation(output):
                    print(
                        "Saved:",
                        create_repository(output, f"{table}_aggregated" if table else None).write(
                            aggregated
                        ),
                    )
            return
        except (OSError, ValueError, TypeError, StorageError) as error:
            print(f"Error: {error}\nPlease try again.")


def main(paradigm):
    if len(sys.argv) > 1:
        from .cli import main as run_cli

        run_cli(paradigm)
    else:
        try:
            interactive(paradigm)
        except (EOFError, KeyboardInterrupt):
            print("\nCancelled.")
