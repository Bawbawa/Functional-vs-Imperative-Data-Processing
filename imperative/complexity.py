"""Time and extra-space complexity of each imperative stage, read from this package.

Symbols: n rows, m columns, k filter conditions, f filled columns, c computed
columns, g groups, s statistics columns, p trend periods. "Extra space" is memory
allocated by the stage beyond its input.
"""

COMPLEXITY = {
    "standardize": {
        "technique": "Copies the table, then overwrites columns of the working frame in for "
        "loops (convert_dtypes still returns one new frame).",
        "time": "O(n·m)",
        "space": "O(n·m): a working copy plus the frame from convert_dtypes",
    },
    "missing": {
        "technique": "A for loop fills each configured column in place on the working copy.",
        "time": "O(n·m + f·n): one scan to validate, O(n) per filled column",
        "space": "O(f·n): one replacement array per filled column",
    },
    "missing_remove": {
        "technique": "dropna(inplace=True) on the working copy.",
        "time": "O(n·m)",
        "space": "O(n·m): pandas rebuilds the table internally",
    },
    "filter": {
        "technique": "A Python for loop visits every row and tests each condition, "
        "stopping at the first that fails.",
        "time": "O(k·n + n·m): an interpreted loop, then the kept rows are copied",
        "space": "O(n) for the kept positions, plus up to O(n·m) for the copied rows",
    },
    "compute": {
        "technique": "Assigns new columns in place. Growth sorts a copy of the table to get "
        "the visiting order, then one for loop remembers the previous value per group in a "
        "dictionary.",
        "time": "O(n) per arithmetic column; O(n log n + n·m) per growth column",
        "space": "O(n) per new column; O(n·m) for the sorted copy used by growth",
    },
    "aggregate": {
        "technique": "One for loop over the rows updates dictionaries of totals, counts, "
        "minimums and maximums; then the keys are sorted.",
        "time": "O(n + g log g), in interpreted Python",
        "space": "O(g): only the per-group accumulators",
    },
    "statistics": {
        "technique": "sorted() the values, then accumulator loops for the sum and the "
        "squared deviations; the median and quartiles are read from the sorted list "
        "by index (with linear interpolation for quartiles).",
        "time": "O(s·n log n): sorting",
        "space": "O(n): the sorted list",
    },
    "correlation": {
        "technique": "Two accumulator loops over the pairs: one for the means, one for "
        "the covariance and variances.",
        "time": "O(n)",
        "space": "O(n): the pairs only",
    },
    "trend": {
        "technique": "A dictionary of running totals per period, then sorted() periods.",
        "time": "O(n + p log p)",
        "space": "O(n) rows from the shared helper, O(p) totals",
    },
    "quality": {
        "technique": "isna().sum(), then a for loop copies the counts into dictionaries.",
        "time": "O(n·m)",
        "space": "O(n·m): a temporary true/false mask of the table",
    },
}
