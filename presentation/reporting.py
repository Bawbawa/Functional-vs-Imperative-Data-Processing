"""Render batch artifacts using an injected dataset writer factory."""

import json
from pathlib import Path
from typing import Callable

from application.ports import DatasetWriter


def export_results(
    result: dict,
    output: Path,
    writer_factory: Callable[[Path], DatasetWriter],
    charts: bool = False,
) -> dict:
    """Reserve a fresh output directory to prevent accidental overwrites."""
    output.mkdir(parents=True, exist_ok=False)
    writer_factory(output / "processed.csv").write(result["data"])
    report = {key: result[key] for key in ("summary", "correlation", "quality")}
    (output / "report.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    for name in ("aggregation", "trend"):
        frame = result[name]
        if frame is None:
            continue
        writer_factory(output / f"{name}.csv").write(frame)
        if charts and not frame.empty:
            from .charts import save_chart

            save_chart(
                frame,
                *frame.columns,
                output / f"{name}.png",
                kind="line" if name == "trend" else "bar",
            )
    return report
