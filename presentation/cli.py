"""Repeatable command-line I/O; all processing is delegated to the chosen core."""

import argparse
import json
from pathlib import Path
from typing import Any

from application.ports import StorageError
from application.runtime import ApplicationRuntime
from application.service import process_dataset

from .reporting import export_results


def _load_specification(config_path: Path | None) -> dict[str, Any]:
    if config_path is None:
        return {}
    try:
        spec = json.loads(config_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError(f"Invalid JSON configuration in {config_path}: {error}") from error
    if not isinstance(spec, dict):
        raise ValueError("Configuration must be a JSON object.")
    return spec


def main(runtime: ApplicationRuntime, argv: list[str] | None = None) -> None:
    formats = ", ".join(name.upper() for name in runtime.supported_formats)
    parser = argparse.ArgumentParser(description=f"{runtime.name.title()} data processing pipeline")
    parser.add_argument("source", type=Path, help=f"Dataset source ({formats})")
    parser.add_argument("--config", type=Path, help="JSON pipeline specification")
    parser.add_argument("--table", help="Table name for multi-table sources")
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
        spec = _load_specification(args.config)
        reader = runtime.repositories(args.source, args.table)
        result = process_dataset(reader, style.pipeline, spec, style)
        report = export_results(result, args.output, runtime.repositories, args.charts)
    except (OSError, ValueError, StorageError) as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2, allow_nan=False))
    print(f"Results saved to {args.output.resolve()}")
