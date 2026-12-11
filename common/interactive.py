"""Optional analysis at the interactive I/O boundary."""

import importlib
import json


def analyze(dataset, paradigm):
    if input("\nRun statistical analysis? [y/N]: ").strip().lower() != "y":
        return
    analysis = importlib.import_module(f"{paradigm}.analysis")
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
            from pathlib import Path

            from .charts import save_chart

            if Path(path).exists():
                raise ValueError("Chart output already exists.")
            save_chart(frame, "period", "total", path, "line")
