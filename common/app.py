"""Interactive shell shared by both paradigms; processing stays in separate modules."""

import importlib
import sqlite3
import sys

from . import prompts
from .interactive import analyze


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
    loader, schema, missing, standardization, transform, saver = (
        importlib.import_module(f"{paradigm}.{name}")
        for name in ("loaders", "schema", "missing_values", "standardization", "transform", "saver")
    )
    while True:
        try:
            source = schema.validate_path(prompts.get_dataset_path())
            format = schema.detect_format(source)
            if not prompts.confirm_format(format):
                continue
            table = None
            if format == "sqlite":
                tables = loader.get_sqlite_tables(source)
                if not tables:
                    raise ValueError("The database has no tables.")
                table = prompts.select_sqlite_table(tables)
                if not prompts.confirm_table(table):
                    continue
            dataset = loader.load_dataset(source, format, table)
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
            analyze(dataset, paradigm)
            output = saver.build_output_path(source)
            if prompts.confirm_save(output):
                print("Saved:", saver.save_dataset(dataset, output, format, table))
            if aggregated is not None:
                output = saver.build_output_path(source, "aggregated")
                if prompts.confirm_save_aggregation(output):
                    print(
                        "Saved:",
                        saver.save_dataset(
                            aggregated, output, format, f"{table}_aggregated" if table else None
                        ),
                    )
            return
        except (OSError, ValueError, TypeError, sqlite3.Error) as error:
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
