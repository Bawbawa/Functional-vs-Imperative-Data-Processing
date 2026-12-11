"""Chart rendering is an I/O boundary, shared by both processing styles."""

from pathlib import Path

from matplotlib.figure import Figure


def save_chart(dataset, x, y, path, kind="bar"):
    if kind not in ("bar", "line"):
        raise ValueError("Chart kind must be bar or line.")
    if x not in dataset or y not in dataset:
        raise ValueError("Chart columns do not exist.")
    figure = Figure(figsize=(8, 4), layout="constrained")
    axes = figure.subplots()
    if kind == "bar":
        axes.bar(dataset[x].astype(str), dataset[y], color="#247b7b")
    else:
        axes.plot(dataset[x].astype(str), dataset[y], marker="o", color="#247b7b")
    axes.set(
        xlabel=x.replace("_", " ").title(),
        ylabel=y.replace("_", " ").title(),
        title=f"{y.replace('_', ' ').title()} by {x.replace('_', ' ').title()}",
    )
    axes.tick_params(axis="x", rotation=30)
    axes.grid(axis="y", alpha=0.2)
    path = Path(path)
    figure.savefig(path, dpi=150)
    return path
