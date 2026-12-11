"""Render batch artifacts using injected dataset and chart writer contracts."""

import json
import shutil
from collections.abc import Callable
from pathlib import Path

from application.contracts import BatchReport, PipelineResult
from application.ports import ChartWriter, DatasetWriter

from .charts import save_chart


def export_results(
    result: PipelineResult,
    output: Path,
    writer_factory: Callable[[Path], DatasetWriter],
    charts: bool = False,
    chart_writer: ChartWriter = save_chart,
) -> BatchReport:
    """Reserve a fresh output directory and roll it back completely if any export fails."""
    output.mkdir(parents=True, exist_ok=False)
    try:
        writer_factory(output / "processed.csv").write(result["data"])
        report: BatchReport = {
            "summary": result["summary"],
            "correlation": result["correlation"],
            "quality": result["quality"],
        }
        (output / "report.json").write_text(
            json.dumps(report, indent=2, allow_nan=False) + "\n",
            encoding="utf-8",
        )
        for name in ("aggregation", "trend"):
            frame = result[name]
            if frame is None:
                continue
            writer_factory(output / f"{name}.csv").write(frame)
            if charts and not frame.empty:
                x_col, y_col = frame.columns[0], frame.columns[1]
                chart_writer(
                    frame,
                    x_col,
                    y_col,
                    output / f"{name}.png",
                    kind="line" if name == "trend" else "bar",
                )
    except Exception:
        shutil.rmtree(output, ignore_errors=True)
        raise
    return report
