"""Time and extra-space complexity of each functional stage, read from this package.

Symbols: n rows, m columns, k filter conditions, f filled columns, c computed
columns, g groups, s statistics columns, p trend periods. "Extra space" is memory
allocated by the stage beyond its input.
"""

COMPLEXITY = {
    "standardize": {
        "technique": "Five pure steps chained with DataFrame.pipe; each returns a new "
        "frame (rename, convert_dtypes, assign).",
        "time": "O(n·m)",
        "space": "O(n·m): a new frame per step",
    },
    "missing": {
        "technique": "functools.reduce over the configured columns; fill_column returns a "
        "deep copy of the whole table for every column, so no input is ever changed.",
        "time": "O(f·n·m): one full copy per filled column",
        "space": "O(n·m): several full copies alive at once",
    },
    "missing_remove": {
        "technique": "dropna returns a new frame, followed by a defensive deep copy.",
        "time": "O(n·m)",
        "space": "O(n·m)",
    },
    "filter": {
        "technique": "One boolean mask per condition, combined with reduce(operator.and_). "
        "pandas evaluates each mask in compiled code.",
        "time": "O(k·n + n·m): compiled mask loops, then the kept rows are taken",
        "space": "O(n) for the masks, plus up to O(n·m) for the kept rows",
    },
    "compute": {
        "technique": "reduce over the column specs; assign returns a new frame. Growth "
        "sorts a copy, then uses groupby().shift() (vectorized).",
        "time": "O(n) per arithmetic column; O(n log n + n·m) per growth column",
        "space": "O(n) per new column; O(n·m) for the sorted copy used by growth",
    },
    "aggregate": {
        "technique": "Declarative groupby(sort=True).agg(): hash grouping in compiled code.",
        "time": "O(n + g log g)",
        "space": "O(n + g): group codes for every row",
    },
    "statistics": {
        "technique": "statistics.mean, median, variance, stdev and quantiles over a tuple of the column's "
        "values. The statistics module uses exact arithmetic, so it is slow per value.",
        "time": "O(s·n log n): median sorts",
        "space": "O(n)",
    },
    "correlation": {
        "technique": "Unzip the pairs into x and y tuples, map() the deviations into new "
        "tuples, then sum generator expressions.",
        "time": "O(n)",
        "space": "O(n): five tuples (pairs, x, y, and two deviation tuples)",
    },
    "trend": {
        "technique": "Build a DataFrame of (period, value) rows and groupby().sum().",
        "time": "O(n + p log p)",
        "space": "O(n)",
    },
    "quality": {
        "technique": "isna().sum() expressions turned into dictionaries.",
        "time": "O(n·m)",
        "space": "O(n·m): a temporary true/false mask of the table",
    },
}
