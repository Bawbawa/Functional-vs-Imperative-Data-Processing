"""Pure statistical analysis using expressions and immutable intermediate values."""

from math import sqrt
from statistics import mean, median, quantiles, stdev, variance

import pandas as pd

from common.validation import numeric_pairs, numeric_values, trend_rows


def _quartiles(values):
    """First and third quartile with linear interpolation; None when empty."""
    if not values:
        return None, None
    first, _, third = quantiles(values, n=4, method="inclusive")
    return first, third


def _summary(values):
    p25, p75 = _quartiles(values)
    return {
        "count": len(values),
        "mean": mean(values) if values else None,
        "median": median(values) if values else None,
        "variance": variance(values) if len(values) > 1 else None,
        "std_dev": stdev(values) if len(values) > 1 else None,
        "min": min(values) if values else None,
        "p25": p25,
        "p75": p75,
        "max": max(values) if values else None,
    }


def summarize(dataset, columns):
    """Sample variance (n-1); undefined statistics are None; ignore nonfinite values."""
    return {column: _summary(numeric_values(dataset, column)) for column in columns}


def correlation(dataset, left, right):
    """Pearson correlation over complete finite pairs; None if undefined."""
    pairs = numeric_pairs(dataset, left, right)
    if len(pairs) < 2:
        return None
    xs, ys = tuple(zip(*pairs))
    mean_x, mean_y = mean(xs), mean(ys)
    dx = tuple(map(lambda x: x - mean_x, xs))
    dy = tuple(map(lambda y: y - mean_y, ys))
    denominator = sqrt(sum(x * x for x in dx) * sum(y * y for y in dy))
    return sum(x * y for x, y in zip(dx, dy)) / denominator if denominator else None


def trend(dataset, date, column, frequency="M"):
    """Chronological totals per day, month, or year; missing periods are omitted."""
    rows = trend_rows(dataset, date, column, frequency)
    frame = pd.DataFrame(rows, columns=["period", "total"])
    return frame.groupby("period", as_index=False, sort=True)["total"].sum()
