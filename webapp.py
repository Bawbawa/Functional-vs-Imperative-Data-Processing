"""Launch the browser interface: both processing styles side by side.

python -m webapp                # opens http://127.0.0.1:8000/
python -m webapp --port 8080 --no-browser
"""

import argparse
import json
from pathlib import Path

from bootstrap import create_repository, create_runtime
from presentation.web import DatasetStore, WebApplication, serve

ROOT = Path(__file__).resolve().parent
SAMPLE_CSV = ROOT / "tests" / "fixtures" / "sales.csv"
SAMPLE_JSON = ROOT / "tests" / "fixtures" / "sales.json"
DEMO_CONFIG = ROOT / "config" / "demo.json"


def build_app() -> WebApplication:
    runtimes = {name: create_runtime(name) for name in ("functional", "imperative")}
    store = DatasetStore()
    # A populated multi-table database, built from the CSV like Create_SQLiteDB.py does.
    demo_db = store.root / "demo_sales.db"
    sales = create_repository(SAMPLE_CSV).read()
    create_repository(demo_db, "sales").write(sales)
    create_repository(demo_db, "sales_regions").write(
        sales[["Region"]].dropna().drop_duplicates().reset_index(drop=True)
    )
    samples = {"sales.csv": SAMPLE_CSV, "sales.json": SAMPLE_JSON, "demo_sales.db": demo_db}
    demo_spec = json.loads(DEMO_CONFIG.read_text(encoding="utf-8"))
    return WebApplication(runtimes=runtimes, samples=samples, demo_spec=demo_spec, store=store)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Functional vs. imperative web interface")
    parser.add_argument("--port", type=int, default=8000, help="Port (default 8000)")
    parser.add_argument("--no-browser", action="store_true", help="Do not open a browser tab")
    args = parser.parse_args(argv)
    serve(build_app(), port=args.port, open_browser=not args.no_browser)


if __name__ == "__main__":
    main()
