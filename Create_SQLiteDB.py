"""Create a populated demo database from the sales CSV, only when invoked."""

import argparse
from pathlib import Path

from application.ports import StorageError
from bootstrap import create_repository


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", nargs="?", type=Path, default=Path("sales.db"))
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Output already exists; choose a new database path.")
    source = Path(__file__).parent / "tests" / "fixtures" / "sales.csv"
    try:
        create_repository(args.output, "sales").write(create_repository(source).read())
    except (StorageError, ValueError) as error:
        parser.error(str(error))
    print(f"Created {args.output} with populated sales table.")


if __name__ == "__main__":
    main()
