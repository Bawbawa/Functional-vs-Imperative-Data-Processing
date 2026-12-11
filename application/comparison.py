"""Check that two pipeline results agree, within floating-point tolerance."""

import math

import pandas as pd

from .contracts import PipelineResult

_FRAMES = ("data", "aggregation", "trend")


def _close(left: float | None, right: float | None, tolerance: float) -> bool:
    if left is None or right is None:
        return left is right
    if math.isnan(left) or math.isnan(right):
        return math.isnan(left) and math.isnan(right)
    return abs(left - right) <= tolerance * max(1.0, abs(left))


def compare_results(
    left: PipelineResult, right: PipelineResult, tolerance: float = 1e-9
) -> list[str]:
    """Return a readable list of differences; an empty list means the results match."""
    differences = []
    for key in _FRAMES:
        a, b = left[key], right[key]
        if a is None or b is None:
            if a is not b:
                differences.append(f"{key}: only one result has this table")
            continue
        try:
            pd.testing.assert_frame_equal(
                a.reset_index(drop=True),
                b.reset_index(drop=True),
                check_dtype=False,
                rtol=tolerance,
            )
        except AssertionError as error:
            differences.append(f"{key}: {str(error).splitlines()[0]}")
    if left["summary"].keys() != right["summary"].keys():
        differences.append("summary: different columns")
    else:
        for column, metrics in left["summary"].items():
            for metric, value in metrics.items():
                if not _close(value, right["summary"][column][metric], tolerance):
                    differences.append(f"summary.{column}.{metric} differs")
    if not _close(left["correlation"], right["correlation"], tolerance):
        differences.append("correlation differs")
    if left["quality"] != right["quality"]:
        differences.append("quality report differs")
    return differences
