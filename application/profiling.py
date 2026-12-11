"""Measure each pipeline stage's time and memory, and how a whole run grows with rows.

The stage runner calls a processing style's own stage functions in the same order as
both ``run_pipeline`` functions, so the per-stage numbers describe the real code.
Time and memory are never measured in the same pass: ``tracemalloc`` slows Python down
by a factor of two or more. Both are process-wide, so measurements are serialized.
"""

import gc
import math
import threading
import tracemalloc
from collections.abc import Callable, Mapping
from time import perf_counter
from typing import Any

import pandas as pd

from .contracts import PipelineResult
from .processing import ProcessingStyle

STAGE_LABELS = {
    "standardize": "Standardize",
    "missing": "Missing values",
    "filter": "Filter rows",
    "compute": "Compute columns",
    "aggregate": "Aggregate",
    "statistics": "Statistics",
    "correlation": "Correlation",
    "trend": "Trend",
    "quality": "Quality report",
}

# Work done by shared helpers in common/, identical in both implementations.
SHARED_NOTES = {
    "standardize": "Date parsing is shared code (common.validation.parse_date), called once "
    "per date cell by both versions; it dominates this stage.",
    "statistics": "Both read the column through the shared numeric_values helper, which "
    "builds a tuple of the finite values: O(n).",
    "correlation": "Both read complete pairs through the shared numeric_pairs helper: O(n).",
    "trend": "Both read (period, value) rows through the shared trend_rows helper: O(n).",
}

_LOCK = threading.Lock()


def measurement_lock() -> threading.Lock:
    """Hold this while timing anything, so no two measurements overlap."""
    return _LOCK


class _Meter:
    """Records per-stage time, or per-stage traced peak memory, for one staged run."""

    def __init__(self, memory: bool = False) -> None:
        self.memory = memory
        self.seconds: dict[str, float] = {}
        self.peak_bytes: dict[str, int] = {}
        self.overall_peak = 0
        self._run_start = 0

    def begin(self) -> None:
        if self.memory:
            self._run_start = tracemalloc.get_traced_memory()[0]

    def __call__(self, stage: str, function: Callable[..., Any], *args: Any) -> Any:
        if not self.memory:
            start = perf_counter()
            output = function(*args)
            self.seconds[stage] = self.seconds.get(stage, 0.0) + perf_counter() - start
            return output
        tracemalloc.reset_peak()
        before = tracemalloc.get_traced_memory()[0]
        output = function(*args)
        peak = tracemalloc.get_traced_memory()[1]
        self.peak_bytes[stage] = max(self.peak_bytes.get(stage, 0), peak - before)
        self.overall_peak = max(self.overall_peak, peak - self._run_start)
        return output


def run_stages(
    style: ProcessingStyle,
    dataset: pd.DataFrame,
    spec: Mapping[str, Any],
    meter: Callable[..., Any] | None = None,
) -> PipelineResult:
    """Run the pipeline one stage at a time; returns the same result as run_pipeline."""
    measure = meter if meter is not None else (lambda stage, function, *args: function(*args))
    if isinstance(meter, _Meter):
        meter.begin()
    # In-place (imperative) stages must never touch the caller's data.
    working = dataset.copy(deep=True)
    if spec.get("standardize", True):
        working = measure("standardize", style.standardize, working)
    missing_values = style.missing
    before = measure("quality", missing_values.analyze_missing_values, working)
    missing = spec.get("missing")
    if isinstance(missing, str):
        working = measure("missing", missing_values.apply_global_action, working, missing)
    elif missing:
        working = measure("missing", missing_values.apply_column_strategies, working, missing)
    transform = style.transform
    # Both pipelines always run the filter and compute steps, even with nothing to do.
    working = measure("filter", transform.filter_rows, working, spec.get("filters", ()))
    working = measure(
        "compute", transform.compute_columns, working, spec.get("computed_columns", ())
    )
    aggregation_spec = spec.get("aggregation")
    aggregation = (
        measure(
            "aggregate",
            transform.aggregate,
            working,
            aggregation_spec["group_by"],
            aggregation_spec["column"],
            aggregation_spec["function"],
        )
        if aggregation_spec
        else None
    )
    analysis = style.analysis
    settings = spec.get("analysis", {})
    pair, period = settings.get("correlation"), settings.get("trend")
    summary = measure("statistics", analysis.summarize, working, settings.get("columns", ()))
    correlation = measure("correlation", analysis.correlation, working, *pair) if pair else None
    trend = (
        measure("trend", lambda frame: analysis.trend(frame, **period), working) if period else None
    )
    after = measure("quality", missing_values.analyze_missing_values, working)
    return {
        "data": working,
        "aggregation": aggregation,
        "summary": summary,
        "correlation": correlation,
        "trend": trend,
        "quality": {
            "input_rows": len(dataset),
            "output_rows": len(working),
            "missing_before": before["total_missing"],
            "missing_after": after["total_missing"],
        },
    }


def _traced(function: Callable[[], Any]) -> tuple[Any, int]:
    """Run once under tracemalloc; return the output and the peak bytes it allocated."""
    gc.collect()
    started = not tracemalloc.is_tracing()
    if started:
        tracemalloc.start()
    try:
        tracemalloc.reset_peak()
        before = tracemalloc.get_traced_memory()[0]
        output = function()
        return output, tracemalloc.get_traced_memory()[1] - before
    finally:
        if started:
            tracemalloc.stop()


def _ordered(stages: Mapping[str, Any]) -> list[str]:
    return [stage for stage in STAGE_LABELS if stage in stages]


def profile_style(
    style: ProcessingStyle,
    dataset: pd.DataFrame,
    spec: Mapping[str, Any],
    target_seconds: float = 0.4,
    max_repeats: int = 25,
) -> dict[str, Any]:
    """Best-of-N stage times plus one traced pass for memory.

    The first pass also warms caches; taking the minimum over repeats discards it.
    Slow datasets get a single pass, where warm-up cost is negligible anyway.
    """
    with _LOCK:
        gc.collect()
        start = perf_counter()
        meter = _Meter()
        result = run_stages(style, dataset, spec, meter)
        single = perf_counter() - start
        best = dict(meter.seconds)
        repeats = max(1, min(max_repeats, math.ceil(target_seconds / max(single, 1e-6))))
        if repeats > 1:
            repeats = max(repeats, 3)  # at least two warm passes besides the cold one
        for _ in range(repeats - 1):
            meter = _Meter()
            run_stages(style, dataset, spec, meter)
            best = {stage: min(best[stage], meter.seconds[stage]) for stage in best}

        gc.collect()
        memory = _Meter(memory=True)
        started = not tracemalloc.is_tracing()
        if started:
            tracemalloc.start()
        try:
            run_stages(style, dataset, spec, memory)
        finally:
            if started:
                tracemalloc.stop()
        # The headline figure traces the real pipeline, as the scaling test does.
        _, pipeline_peak = _traced(lambda: style.pipeline(dataset, spec))
    return {
        "repeats": repeats,
        "stages": [
            {
                "stage": stage,
                "label": STAGE_LABELS[stage],
                "seconds": best[stage],
                "peak_bytes": memory.peak_bytes.get(stage, 0),
            }
            for stage in _ordered(best)
        ],
        "total_seconds": sum(best.values()),
        "peak_bytes": pipeline_peak,
        "result": result,
    }


def growth_exponent(sizes: list[float], values: list[float]) -> float | None:
    """Least-squares slope of log(value) against log(size): value grows like size**slope."""
    points = [(math.log(x), math.log(y)) for x, y in zip(sizes, values) if x > 0 and y > 0]
    if len(points) < 3:
        return None
    mean_x = sum(x for x, _ in points) / len(points)
    mean_y = sum(y for _, y in points) / len(points)
    spread = sum((x - mean_x) ** 2 for x, _ in points)
    if spread == 0:
        return None
    return sum((x - mean_x) * (y - mean_y) for x, y in points) / spread


def _best_stage_times(
    style: ProcessingStyle, data: pd.DataFrame, spec: Mapping[str, Any], passes: int
) -> dict[str, float]:
    best: dict[str, float] = {}
    for _ in range(passes):
        gc.collect()
        meter = _Meter()
        run_stages(style, data, spec, meter)
        best = {s: min(best.get(s, math.inf), t) for s, t in meter.seconds.items()}
    return best


def measure_scaling(
    styles: Mapping[str, ProcessingStyle],
    dataset: pd.DataFrame,
    spec: Mapping[str, Any],
    budget_seconds: float = 15.0,
    min_rows: int = 100,
    max_sizes: int = 6,
    max_rows: int = 200_000,
    max_base_rows: int = 5_000,
    min_sizes: int = 3,
) -> dict[str, Any]:
    """Time each stage and trace whole-run memory on 1x, 2x, 4x ... copies of the dataset.

    Whole copies keep every value, gap, group and period of the original, so the
    same configuration stays valid; only the row count changes (groups and periods
    stay fixed). Sizes keep doubling while the next one is expected to fit the budget.
    A timed warm-up predicts the cost first: if three sizes cannot fit the budget,
    it fails fast instead of running for minutes.
    """
    if dataset.empty:
        raise ValueError("The dataset has no rows.")
    if len(dataset) > max_base_rows:
        # The first size is the dataset itself, so the budget cannot bound it.
        raise ValueError(
            f"The scaling test runs on datasets of up to {max_base_rows:,} rows; this one has "
            f"{len(dataset):,}. The stage-by-stage measurement above still applies."
        )
    factor = max(1, math.ceil(min_rows / len(dataset)))
    points: list[dict[str, Any]] = []
    started = perf_counter()
    with _LOCK:
        # Warm up on the first size itself: it also measures what one size costs.
        first = pd.concat([dataset] * factor, ignore_index=True) if factor > 1 else dataset
        warm = 0.0
        for style in styles.values():
            start = perf_counter()
            run_stages(style, first, spec)
            warm += perf_counter() - start
        # Each size costs about two timed passes plus one traced pass (~2.5x slower),
        # and each doubling about doubles it: 1 + 2 + 4 ... times the first size.
        needed = warm * 4.5 * (2**min_sizes - 1)
        if needed > budget_seconds * 1.3:
            raise ValueError(
                f"The scaling test needs {min_sizes} sizes (1x, 2x, 4x this data); with this "
                f"dataset and configuration that would take about {needed:.0f} s, over the "
                f"{budget_seconds:.0f} s limit. Run it on a smaller sample of your data."
            )
        while len(points) < max_sizes:
            data = pd.concat([dataset] * factor, ignore_index=True) if factor > 1 else dataset
            point_start = perf_counter()
            point: dict[str, Any] = {"rows": len(data), "paradigms": {}}
            for name, style in styles.items():
                stages = _best_stage_times(style, data, spec, passes=2)
                _, peak = _traced(lambda style=style: style.pipeline(data, spec))
                point["paradigms"][name] = {
                    "seconds": sum(stages.values()),
                    "peak_bytes": peak,
                    "stages": stages,
                }
            points.append(point)
            cost = perf_counter() - point_start
            elapsed = perf_counter() - started
            if elapsed + 2.1 * cost > budget_seconds or len(data) * 2 > max_rows:
                break
            factor *= 2
    sizes = [point["rows"] for point in points]

    def series(name: str, pick: Callable[[dict[str, Any]], float]) -> float | None:
        return growth_exponent(sizes, [pick(point["paradigms"][name]) for point in points])

    return {
        "points": points,
        "stages": _ordered(points[-1]["paradigms"][next(iter(styles))]["stages"]),
        "labels": STAGE_LABELS,
        "growth": {
            name: {
                "time": series(name, lambda p: p["seconds"]),
                "memory": series(name, lambda p: p["peak_bytes"]),
                "stages": {
                    stage: series(name, lambda p, stage=stage: p["stages"][stage])
                    for stage in points[-1]["paradigms"][name]["stages"]
                },
            }
            for name in styles
        },
        "elapsed_seconds": perf_counter() - started,
    }
