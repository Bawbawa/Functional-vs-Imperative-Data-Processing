# Architecture and design decisions

The program has two independent processing cores and one shared infrastructure
layer. SQL belongs inside the SQLite repository, never in a menu, service,
processing function, or demo script.

```mermaid
flowchart TD
    Entry[functional.main / imperative.main] --> UI[presentation: menus and CLI]
    Entry --> Wiring[bootstrap: select and inject implementations]
    Wiring --> Runtime[immutable runtime with explicit capability contracts]
    Runtime --> UI
    UI --> Service[application.service]
    Service --> Ports[application.ports: reader and pipeline contracts]
    Wiring --> Repos[infrastructure.repositories: CSV / JSON / SQLite]
    Wiring --> Cores[functional / imperative processing strategies]
    Repos -. implement .-> Ports
    Cores -. satisfy pipeline contract .-> Ports
```

`bootstrap.py` is the composition root. It is the place allowed to know both
concrete storage adapters and the chosen processing style. Entry points create an
immutable `ApplicationRuntime` and pass it to presentation. Presentation never
imports the composition root or resolves its own dependencies. Adding a new format
means implementing its repository and registering it here; the service and both
processing pipelines remain unchanged.

## Responsibilities

| Module | Responsibility |
|---|---|
| `application/contracts.py` | Explicit `TypedDict` result, summary, quality, and missing-data structures |
| `application/ports.py` | Runtime-checkable reader, writer, table catalog, chart writer, and pipeline ports; storage errors |
| `application/processing.py` | Explicit cleaning, transformation, and analysis capabilities |
| `application/runtime.py` | Immutable injected runtime, optional catalog lookup, and repository factory contract |
| `application/service.py` | Coordinate dataset loading, table listing, saving, and validated batch processing |
| `infrastructure/repositories/csv.py` | UTF-8 CSV reading/writing only |
| `infrastructure/repositories/json.py` | UTF-8 JSON reading/writing only |
| `infrastructure/repositories/sqlite.py` | `SQLiteTableCatalog` (schema discovery) and `SQLiteRepository` (SQL, identifier quoting, connections, persistence) |
| `bootstrap.py` | Extensible format and strategy registries (`register_format`, `register_processing_style`) |
| `presentation/app.py` | Decomposed interactive workflow delegating persistence to `application.service` |
| `presentation/cli.py` | Parse command-line arguments, load UTF-8 config, and invoke the batch use case |
| `presentation/prompts.py` | Format-agnostic input prompts and menu validation |
| `presentation/reporting.py` | Atomic batch export through injected dataset and chart writers with rollback on failure |
| `presentation/charts.py` | Chart rendering |
| `presentation/interactive.py` | Interactive analysis display with injectable chart writer |
| `presentation/paths.py` | Choose a non-existing interactive output filename |
| `presentation/web.py` | Local HTTP adapter: uploads, preview, and runs through `application.service`; strict JSON output |
| `presentation/web_static/index.html` | Browser UI: pipeline form, SVG charts with tooltips and table views, paradigm comparison |
| `application/comparison.py` | Compare two `PipelineResult`s with tolerance (used by the web app and `scripts/compare.py`) |
| `application/profiling.py` | Stage runner (same order as both pipelines, guarded by an equality test), per-stage time and `tracemalloc` memory, scaling and fitted growth |
| `functional/complexity.py`, `imperative/complexity.py` | Each paradigm's per-stage technique and Big-O, injected through `ProcessingStyle.complexity` |
| `webapp.py` | Web composition root: builds both runtimes, sample datasets, and the demo configuration |
| `functional/`, `imperative/` | Cleaning, standardization, transformation, analysis, pipeline |
| `common/validation.py` | Pure parsing, column checks, and upfront pipeline specification validation |

## SOLID, applied concretely

- **Single responsibility:** storage adapters do persistence (`SQLiteTableCatalog` lists tables while `SQLiteRepository` reads/writes a table), processors transform data, `application.service` coordinates use cases, and presentation handles user interaction.
- **Open/closed:** `bootstrap.register_format` binds extensions, repository builders, and optional multi-table catalogs in one place. Presentation contains zero format-name branches (not even `"sqlite"`): adding a new single- or multi-table format requires no edits to `application` or `presentation`.
- **Liskov substitution:** every repository provides the same read/write behavior and `StorageError` contract (including `InvalidStorageTargetError(StorageError, ValueError)` when a multi-table repository is invoked without a valid table). Shared contract tests exercise CSV, JSON, SQLite, and in-memory adapters.
- **Interface segregation:** readers need only `read`, writers only `write`, chart renderers only `ChartWriter`, and multi-table formats expose `TableCatalog` separately via optional `runtime.catalogs(path)` lookup.
- **Dependency inversion:** `application.service` and `presentation` depend on `Protocol` and `TypedDict` contracts in `application/`, never concrete repository classes or dynamic `importlib` lookups.

## Patterns used

1. **Repository:** hide storage representation behind `read()` and `write()`.
2. **Adapter:** each repository translates pandas/file/database operations into the
   shared storage contract and `StorageError`.
3. **Strategy:** choose the functional or imperative pipeline through the same
   callable contract. A strategy can be a function; it needs no artificial class.
4. **Registry / Factory / Composition root:** `register_format` and `create_repository`
   select format and catalog adapters, while `register_processing_style` and
   `create_processing_style` select processing algorithms.
5. **Dependency injection:** both CLI and interactive workflows receive an immutable
   `ApplicationRuntime` assembled once at startup; batch export and interactive
   analysis also accept injectable dataset and chart writers.

Python `@runtime_checkable` `Protocol` classes and `TypedDict` definitions provide
explicit structural contracts without forcing object-oriented class hierarchies onto
the functional and imperative processing cores.

## Persistence policy

- SQLite reads use a read-only URI, so an absent input database is never created.
- SQL and SQLite driver calls exist only in `sqlite.py` (apart from closed test fixtures).
- Table names are quoted as identifiers; missing/blank/NUL table names raise
  `InvalidStorageTargetError` (a `StorageError` and `ValueError`) before opening any file.
- Connections are explicitly closed via `contextlib.closing`.
- Writes replace the requested table, preserving other tables.
- Batch exports (`export_results`) roll back and remove the newly created output
  directory if any dataset write, JSON write, or chart export fails—leaving zero
  partial output behind on either read or write failures.

## API migration

The duplicated `functional.loaders`, `imperative.loaders`, `saver`, `schema`, and
`visualization` modules have been removed. The command-line entry points and
`run_pipeline(dataframe, spec)` processing APIs are unchanged.

```python
from pathlib import Path
from bootstrap import create_repository
from application.service import process_dataset
from functional.pipeline import run_pipeline

reader = create_repository(Path("sales.db"), table="sales")
result = process_dataset(reader, run_pipeline, specification)
create_repository(Path("processed.csv")).write(result["data"])
```

## Web interface

The browser UI is a third presentation adapter beside the CLI and the menus. It
adds no processing logic: `webapp.py` (a composition root, like `bootstrap.py`)
injects both `ApplicationRuntime`s into `presentation.web.WebApplication`, whose
`run` loads the dataset once and passes it to `process_dataset` for each selected
pipeline through an in-memory `DatasetReader`. Timing therefore excludes file
parsing. The timings are single runs (the first pipeline also pays warm-up), so
use `scripts/compare.py` for real measurements. Form fields arrive as text: after
the specification is validated, `application.service.type_filter_values` converts
each filter value to its column's type with a style's `parse_condition_value`
(in "both" mode the first style's, once, outside the timed runs). The CLI uses the
same step through `process_dataset(..., style)`, so a `--config` file with
`"value": "2026-01-10"` on a date column works for both paradigms. Pandas
`TypeError`s caused by settings that do not fit the data become 400 responses
with the message; elsewhere `TypeError` is still left uncaught so real bugs surface.
Results are converted to strict JSON (NaN and infinity
become `null`, dates become ISO strings). The server uses only the standard
library, binds to 0.0.0.0 and accepts any host by default (`--local-only` binds to
127.0.0.1 and rejects foreign `Host`/`Origin` headers), and stores uploads
in a temporary folder removed at shutdown. The request handlers are plain methods,
so `tests/test_web.py` exercises them both directly and over real HTTP.

## Adapter substitution and boundary guards

`tests/test_runtime.py` verifies:
- Injecting an in-memory storage adapter into the real CLI for both paradigms.
- Failing read *and* failing write adapters rolling back cleanly without leaving partial output directories.
- Malformed pipeline JSON configurations failing fast with descriptive validation messages.
- Injecting a custom multi-table format (e.g. virtual DuckDB) into the interactive UI without modifying presentation code.

`tests/test_profiling.py` checks that the stage runner reproduces both pipelines exactly, that measurements never mutate input or leave `tracemalloc` running, and that each paradigm documents every stage.

`tests/test_architecture.py` recursively checks all packages to forbid core/UI imports of concrete infrastructure, forbid SQL/SQLite outside `sqlite.py`, forbid hardcoded `"sqlite"` format branches in presentation, and assert at runtime that every concrete adapter and processing strategy satisfies its `Protocol`.
