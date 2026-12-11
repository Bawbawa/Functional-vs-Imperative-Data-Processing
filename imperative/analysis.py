"""Statistical analysis with loops, local state, and accumulators."""

from common.validation import numeric_values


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
        result[column] = {
            "count": count,
            "mean": average,
            "median": middle,
            "variance": squared / (count - 1) if count > 1 else None,
            "min": values[0] if count else None,
            "max": values[-1] if count else None,
        }
    return result
