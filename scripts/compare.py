"""Check both outputs agree, then measure processing time on the same input."""

import argparse
import importlib
import json
from statistics import median
from time import perf_counter

import pandas as pd


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--copies", type=int, default=100)
    parser.add_argument("--repeats", type=int, default=3)
    args = parser.parse_args()
    if args.copies < 1 or args.repeats < 1:
        parser.error("copies and repeats must be positive")
    data = pd.concat([pd.read_csv("tests/fixtures/sales.csv")] * args.copies, ignore_index=True)
    with open("config/demo.json") as file:
        spec = json.load(file)
    results = {}
    for paradigm in ("functional", "imperative"):
        run = importlib.import_module(f"{paradigm}.pipeline").run_pipeline
        times = []
        for _ in range(args.repeats):
            start = perf_counter()
            results[paradigm] = run(data, spec)
            times.append(perf_counter() - start)
        print(f"{paradigm}: median {median(times):.6f}s, {len(data)} rows, {args.repeats} runs")
    left, right = results["functional"], results["imperative"]
    for key in ("data", "aggregation", "trend"):
        pd.testing.assert_frame_equal(left[key], right[key], check_dtype=False, rtol=1e-10)
    for column in left["summary"]:
        for metric, value in left["summary"][column].items():
            other = right["summary"][column][metric]
            if value is None:
                assert other is None
            else:
                assert abs(value - other) <= 1e-9 * max(1, abs(value))
    assert abs(left["correlation"] - right["correlation"]) < 1e-10
    assert left["quality"] == right["quality"]
    print(
        "Equivalent results confirmed. Timing includes pandas overhead; it is not a universal paradigm ranking."
    )


if __name__ == "__main__":
    main()
