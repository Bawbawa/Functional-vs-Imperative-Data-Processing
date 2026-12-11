"""Repeatable command-line I/O; all processing is delegated to the chosen core."""

import argparse
import json
from pathlib import Path

from application.ports import StorageError
from application.runtime import ApplicationRuntime
from application.service import process_dataset

from .reporting import export_results


def main(runtime: ApplicationRuntime, argv: list[str] | None = None):
    parser = argparse.ArgumentParser(description=f"{runtime.name.title()} data processing pipeline")
    parser.add_argument("source", type=Path, help="CSV, JSON, or SQLite file")
    parser.add_argument("--config", type=Path, help="JSON pipeline specification")
    parser.add_argument("--table", help="SQLite table name")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("output") / runtime.name,
        help="New output directory (must not already exist)",
    )
    parser.add_argument("--charts", action="store_true", help="Export bar and trend PNG charts")
    args = parser.parse_args(argv)
    style = runtime.processing
    try:
        spec = json.loads(args.config.read_text()) if args.config else {}
        if not isinstance(spec, dict):
            raise ValueError("Configuration must be a JSON object.")
        reader = runtime.repositories(args.source, args.table)
        result = process_dataset(reader, style.pipeline, spec)
        report = export_results(result, args.output, runtime.repositories, args.charts)
    except (OSError, ValueError, TypeError, KeyError, StorageError) as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2, allow_nan=False))
    print(f"Results saved to {args.output.resolve()}")
