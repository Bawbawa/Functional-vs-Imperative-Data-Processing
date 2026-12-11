"""Pure statistical analysis using expressions and immutable intermediate values."""

from statistics import mean, median, variance

from common.validation import numeric_values


def _summary(values):
    return {
        "count": len(values),
        "mean": mean(values) if values else None,
        "median": median(values) if values else None,
        "variance": variance(values) if len(values) > 1 else None,
        "min": min(values) if values else None,
        "max": max(values) if values else None,
    }


def summarize(dataset, columns):
    """Sample variance (n-1); undefined statistics are None; ignore nonfinite values."""
    return {column: _summary(numeric_values(dataset, column)) for column in columns}
