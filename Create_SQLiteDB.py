"""Create a populated demo database from the sales CSV, only when invoked."""

import argparse
import sqlite3
from pathlib import Path

import pandas as pd


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", nargs="?", type=Path, default=Path("sales.db"))
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Output already exists; choose a new database path.")
    source = Path(__file__).parent / "tests" / "fixtures" / "sales.csv"
    with sqlite3.connect(args.output) as connection:
        pd.read_csv(source).to_sql("sales", connection, index=False)
    print(f"Created {args.output} with populated sales table.")


if __name__ == "__main__":
    main()
