# Functional vs. Imperative Data Processing

Project 1 for Concepts of Programming Languages: the same dataset pipeline in two
programming styles. Python 3.10+; pandas for tabular data, Matplotlib for optional charts.

## Quick start

Run commands from the repository root:

```bash
python -m venv .venv
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m functional.main tests/fixtures/sales.csv --config config/demo.json --output output/functional --charts
python -m imperative.main tests/fixtures/sales.csv --config config/demo.json --output output/imperative --charts
```

Each command prints analysis and creates `processed.csv`, `aggregation.csv`,
`trend.csv`, `report.json`, `aggregation.png`, and `trend.png`. Output directories
must be new: choose another name for subsequent runs. Input files are preserved.

For guided menus, run `python -m functional.main` or `python -m imperative.main`
without arguments. The menus configure cleaning, filtering, arithmetic/growth,
aggregation, analysis, and saving. Batch mode is the easiest reproducible presentation.
Use `--help` for all command-line options.

## Sources and outputs

CSV, JSON, and SQLite loading/saving are supported. JSON accepts pandas-compatible
records or column-oriented objects. SQLite requires `--table TABLE` in batch mode.
Create a populated demonstration database with:

```bash
python Create_SQLiteDB.py output/demo.db
python -m functional.main output/demo.db --table sales --config config/demo.json --output output/sqlite-demo --charts
```

Create the parent directory first if it does not exist. The generator refuses to
replace an existing database. Interactive output uses the input file's format;
batch output uses convenient CSV files plus a strict JSON report. JSON dataset
exports retain pandas' column orientation and timestamp encoding; standardized
CSV dates are readable ISO dates.

## Organization

| Location | Responsibility |
|---|---|
| `functional/` | Non-mutating cleaning, transformations, analysis, composed pipeline |
| `imperative/` | Loop-based algorithms, accumulators, explicitly mutable local state |
| `application/` | Storage/pipeline contracts and dependency-injected processing service |
| `infrastructure/repositories/` | Separate CSV, JSON, and SQLite persistence adapters |
| `presentation/` | Shared menus, CLI, reports, and chart rendering |
| `common/` | Pure validation helpers |
| `bootstrap.py` | Composition root: selects concrete repositories and processing style |
| `config/demo.json` | Complete, editable demo specification |
| `tests/` | Unit, regression, pipeline, file, and CLI tests; sample datasets |
| `scripts/compare.py` | Output equivalence checks and repeatable timing experiment |
| `docs/architecture.md` | Repository boundaries, SOLID, design patterns, and API migration |
| `docs/comparison.md` | Paradigm explanation and presentation questions |
| `docs/submission.md` | Requirement mapping, behavior contract, and bonus ideas |
| `docs/changes.md` | Detailed record of what was completed, fixed, and reorganized |

Core entry point: `run_pipeline(dataframe, specification)` in either package's
`pipeline.py`. It returns `data`, `aggregation`, `summary`, `correlation`, `trend`,
and `quality`. Neither pipeline changes its input dataset or configuration.
Individual imperative cleaning/column functions deliberately mutate their input.

Persistence goes through repositories. SQL and SQLite driver calls exist only in
`infrastructure/repositories/sqlite.py`. The service depends on reader/pipeline
contracts, and storage adapters are selected in `bootstrap.py`. See
[architecture and SOLID mapping](docs/architecture.md).

## Configuration

See `config/demo.json` for a complete example. Column names refer to standardized
names when `standardize` is true (the default).

- `missing`: omit to keep nulls; use `remove_rows`, `remove_columns`, or
  `remove_empty_columns`; or provide per-column strategies for exactly the columns
  containing missing values. Numeric: `mean`, `median`, `mode`, `zero`, `custom`.
  Categorical: `mode`, `unknown`, `custom`. Custom values use `custom_value`.
- `filters`: AND-combined `{column, operator, value}` conditions. Operators:
  `>`, `>=`, `<`, `<=`, `==`, `!=`. Missing cells never match.
- `computed_columns`: arithmetic (`left`, `operator`, `right`) or growth
  (`column`, optional `order_by` and `group_by`); both require `name` and `type`.
  Arithmetic `right` is a column name or a numeric constant. No arbitrary code execution.
- `aggregation`: `{group_by, column, function}`; sum, mean, count, min, max.
- `analysis`: numeric `columns`, optional two-column `correlation`, and optional
  `trend` with `date`, `column`, and `frequency` (`D`, `M`, or `Y`).

Pipeline order: standardize → handle missing values → filter → compute → aggregate
and analyze. Growth therefore compares retained rows, not rows filtered out earlier.

## Verification

```bash
python -m pytest -q
python -m scripts.compare --copies 100 --repeats 3
```

The comparison checks both implementations' outputs before reporting success.
Timing excludes file I/O but includes pandas work. Results depend on input and
hardware; they do not prove one paradigm is universally faster.

For formatting and linting: `pip install ruff`, then `ruff check .` and
`ruff format --check .`. `requirements-lock.txt` records the exact environment
used for verification; `requirements.txt` allows compatible Python versions.
