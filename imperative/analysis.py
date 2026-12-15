"""Statistical analysis with loops, local state, and accumulators."""

from math import sqrt

import pandas as pd

from common.validation import numeric_pairs, numeric_values, trend_rows


def _percentile(sorted_values, fraction):
    """Linear interpolation between the two closest ranks of a sorted list."""
    count = len(sorted_values)
    if count == 0:
        return None
    position = fraction * (count - 1)
    lower = int(position)
    upper = lower + 1
    if upper >= count:
        return sorted_values[lower]
    weight = position - lower
    return sorted_values[lower] + (sorted_values[upper] - sorted_values[lower]) * weight


def summarize(dataset, columns):
    """Sample variance (n-1); undefined statistics are None; ignore nonfinite values."""
    result = {}
    for column in columns:
        values = sorted(numeric_values(dataset, column))
        count = len(values)
        total = 0.0
        for value in values:
            total += value
        average = total / count if count else None
        middle = None
        if count:
            middle = values[count // 2]
            if count % 2 == 0:
                middle = (values[count // 2 - 1] + middle) / 2
        squared = 0.0
        for value in values:
            squared += (value - average) ** 2
        sample_variance = None
        standard_deviation = None
        if count > 1:
            sample_variance = squared / (count - 1)
            standard_deviation = sqrt(sample_variance)
        result[column] = {
            "count": count,
            "mean": average,
            "median": middle,
            "variance": sample_variance,
            "std_dev": standard_deviation,
            "min": values[0] if count else None,
            "p25": _percentile(values, 0.25),
            "p75": _percentile(values, 0.75),
            "max": values[-1] if count else None,
        }
    return result


def correlation(dataset, left, right):
    """Pearson correlation over complete finite pairs; None if undefined."""
    pairs = numeric_pairs(dataset, left, right)
    if len(pairs) < 2:
        return None
    total_x = total_y = 0.0
    for x, y in pairs:
        total_x += x
        total_y += y
    mean_x, mean_y = total_x / len(pairs), total_y / len(pairs)
    numerator = squared_x = squared_y = 0.0
    for x, y in pairs:
        dx, dy = x - mean_x, y - mean_y
        numerator += dx * dy
        squared_x += dx * dx
        squared_y += dy * dy
    denominator = sqrt(squared_x * squared_y)
    if denominator == 0:
        return None
    return numerator / denominator


def trend(dataset, date, column, frequency="M"):
    """Chronological totals per day, month, or year."""
    totals = {}
    for period, value in trend_rows(dataset, date, column, frequency):
        if period not in totals:
            totals[period] = 0.0
        totals[period] += value
    rows = []
    for period in sorted(totals):
        rows.append((period, totals[period]))
    return pd.DataFrame(rows, columns=["period", "total"])
