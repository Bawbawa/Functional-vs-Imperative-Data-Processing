"""Repeatable command-line I/O; all processing is delegated to the chosen core."""

import argparse
import importlib
import json
import sqlite3
from pathlib import Path


def export_results(result, output, saver, charts=False):
    """Reserve a fresh output directory to prevent accidental overwrites."""
    output.mkdir(parents=True, exist_ok=False)
    saver.save_dataset(result["data"], output / "processed.csv", "csv")
    report = {key: result[key] for key in ("summary", "correlation", "quality")}
    (output / "report.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    for name in ("aggregation", "trend"):
        frame = result[name]
        if frame is None:
            continue
        saver.save_dataset(frame, output / f"{name}.csv", "csv")
        if charts and not frame.empty:
            from .charts import save_chart

            save_chart(
                frame,
                *frame.columns,
                output / f"{name}.png",
                kind="line" if name == "trend" else "bar",
            )
    return report


def main(paradigm):
    parser = argparse.ArgumentParser(description=f"{paradigm.title()} data processing pipeline")
    parser.add_argument("source", type=Path, help="CSV, JSON, or SQLite file")
    parser.add_argument("--config", type=Path, help="JSON pipeline specification")
    parser.add_argument("--table", help="SQLite table name")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("output") / paradigm,
        help="New output directory (must not already exist)",
    )
    parser.add_argument("--charts", action="store_true", help="Export bar and trend PNG charts")
    args = parser.parse_args()
    loader = importlib.import_module(f"{paradigm}.loaders")
    saver = importlib.import_module(f"{paradigm}.saver")
    schema = importlib.import_module(f"{paradigm}.schema")
    pipeline = importlib.import_module(f"{paradigm}.pipeline")
    try:
        source = schema.validate_path(args.source)
        spec = json.loads(args.config.read_text()) if args.config else {}
        if not isinstance(spec, dict):
            raise ValueError("Configuration must be a JSON object.")
        dataset = loader.load_dataset(source, schema.detect_format(source), args.table)
        result = pipeline.run_pipeline(dataset, spec)
        report = export_results(result, args.output, saver, args.charts)
    except (OSError, ValueError, TypeError, KeyError, sqlite3.Error) as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2, allow_nan=False))
    print(f"Results saved to {args.output.resolve()}")
