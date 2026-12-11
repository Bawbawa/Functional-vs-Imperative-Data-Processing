"""Optional analysis at the interactive I/O boundary."""

import json
from pathlib import Path

import pandas as pd

from application.ports import ChartWriter
from application.processing import Analysis

from .charts import save_chart


def offer_aggregation_chart(
    aggregated: pd.DataFrame | None, chart_writer: ChartWriter = save_chart
) -> None:
    """Offer a bar chart of the aggregation table, mirroring the batch --charts export."""
    if aggregated is None or aggregated.empty:
        return
    path = input("Save aggregation bar chart to a new PNG path (Enter to skip): ").strip()
    if not path:
        return
    if Path(path).exists():
        raise ValueError("Chart output already exists.")
    chart_writer(aggregated, aggregated.columns[0], aggregated.columns[1], path, "bar")
    print("Saved chart:", path)


def analyze(
    dataset: pd.DataFrame,
    analysis: Analysis,
    chart_writer: ChartWriter = save_chart,
) -> None:
    if input("\nRun statistical analysis? [y/N]: ").strip().lower() != "y":
        return
    print("Columns:", ", ".join(map(str, dataset.columns)))
    columns = [
        name.strip()
        for name in input("Numeric columns (comma separated): ").split(",")
        if name.strip()
    ]
    print(json.dumps(analysis.summarize(dataset, columns), indent=2))
    pair = input("Correlation: two columns separated by comma (Enter to skip): ").strip()
    if pair:
        names = [name.strip() for name in pair.split(",")]
        if len(names) != 2:
            raise ValueError("Correlation needs exactly two columns.")
        print("Pearson correlation:", analysis.correlation(dataset, *names))
    date = input("Trend date column (Enter to skip): ").strip()
    if date:
        column = input("Trend numeric column: ").strip()
        frame = analysis.trend(dataset, date, column)
        print(frame.to_string(index=False))
        path = input("Save trend chart to a new PNG path (Enter to skip): ").strip()
        if path:
            if Path(path).exists():
                raise ValueError("Chart output already exists.")
            chart_writer(frame, "period", "total", path, "line")
            print("Saved chart:", path)
