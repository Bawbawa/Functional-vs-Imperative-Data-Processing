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
| `application/ports.py` | Reader, writer, table catalog, and pipeline contracts; storage error |
| `application/processing.py` | Explicit cleaning, transformation, and analysis capabilities |
| `application/runtime.py` | Immutable injected runtime and repository factory contract |
| `application/service.py` | Load through an injected reader, then invoke an injected pipeline |
| `infrastructure/repositories/csv.py` | CSV reading/writing only |
| `infrastructure/repositories/json.py` | JSON reading/writing only |
| `infrastructure/repositories/sqlite.py` | SQL, identifier quoting, connections, table listing, persistence |
| `bootstrap.py` | Resolve formats and assemble concrete dependencies |
| `presentation/app.py` | Guided workflow and user decisions |
| `presentation/cli.py` | Parse command-line arguments and invoke the use case |
| `presentation/prompts.py` | Input prompts and menu validation |
| `presentation/reporting.py` | Export results through an injected writer factory |
| `presentation/charts.py` | Chart rendering |
| `presentation/interactive.py` | Interactive analysis display |
| `presentation/paths.py` | Choose a non-existing interactive output filename |
| `functional/`, `imperative/` | Cleaning, standardization, transformation, analysis, pipeline |
| `common/validation.py` | Pure parsing and validation shared by the cores |

## SOLID, applied concretely

- **Single responsibility:** storage adapters do persistence, processors transform
  data, the service coordinates, and presentation handles user interaction.
- **Open/closed:** new storage adapters or processing strategies do not require
  editing `process_dataset`. Registration changes belong in the composition root.
- **Liskov substitution:** every repository provides the same read/write behavior
  and storage-error contract. Shared contract tests exercise CSV, JSON, and SQLite.
  The in-memory test reader also works with the service without a file or database.
- **Interface segregation:** readers need only `read`, writers only `write`.
  `TableCatalog` is separate: CSV/JSON are not forced to invent table-listing methods.
- **Dependency inversion:** the service imports protocols, not concrete repository
  classes. Its reader and processing function are supplied by its caller. Exporting
  similarly receives a writer factory rather than constructing storage adapters.

## Patterns used

1. **Repository:** hide storage representation behind `read()` and `write()`.
2. **Adapter:** each repository translates pandas/file/database operations into the
   shared storage contract and `StorageError`.
3. **Strategy:** choose the functional or imperative pipeline through the same
   callable contract. A strategy can be a function; it needs no artificial class.
4. **Factory/composition root:** `create_repository` selects a format adapter,
   while `create_processing_style` selects the algorithms.
5. **Dependency injection:** the service receives its reader and pipeline; report
   export receives its writer factory. No container framework or service locator
   is needed inside these operations. Presentation receives the same dependencies
   explicitly, and its tests can substitute in-memory adapters without patching
   modules or creating source files.

Python `Protocol` provides structural interfaces. Implementations do not inherit
from a large abstract base class; their methods satisfy the contract. The two
processing cores retain functions because the assignment explicitly compares
functional and imperative processing, not two object-oriented class hierarchies.

## Persistence policy

- SQLite reads use a read-only URI, so an absent input database is never created.
- SQL and SQLite driver calls exist only in `sqlite.py` (apart from test fixtures).
- Table names are quoted as identifiers; parameters cannot bind an SQL identifier.
- Connections are explicitly closed. A SQLite transaction context alone would not
  close a connection, so the repository also uses `contextlib.closing`.
- Writes replace the requested table, preserving other tables. This is the previous
  API's policy, not an append or migration API. Programmatic callers choose targets;
  the interfaces provide output-name/directory collision protection.
- SQL/driver errors are translated into `StorageError`. Presentation does not catch
  SQLite-specific exception types.

Keeping two short SQL statements in the repository is intentional. A separate SQL
file or ORM would add indirection without improving this generic dataset reader.
The important boundary is that no caller needs to know the query or connection.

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

For tests, inject a small object implementing `read()` instead of creating a real
file. Test the actual storage adapters separately with temporary CSV/JSON/SQLite
files. Architectural tests prevent the processing/application layers from importing
storage/UI modules and prevent SQL driver calls outside the SQLite repository.


## Adapter substitution verified through the UI

`tests/test_runtime.py` injects an in-memory storage adapter into the real CLI.
The CLI reads from that adapter and writes processed data back to it despite the
input filename not existing. A second test injects a failing adapter and verifies
a readable error without partial output. Both processing strategies use the same
runtime contract. Architecture guards also forbid presentation imports of
`bootstrap` or `importlib` and prevent generic module objects in the contracts.
