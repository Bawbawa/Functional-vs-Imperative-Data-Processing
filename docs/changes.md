# Changes made

## Completed previously empty functionality

- Implemented `analysis.py` in both packages: count, mean, median, sample variance,
  min/max, Pearson correlation, and day/month/year totals.
- Implemented both `pipeline.py` modules with the same input/output contract and
  ordered cleaning, transformation, aggregation, analysis, and quality reports.
- Implemented optional chart rendering and visualization exports.
- Filled `requirements.txt` and added formatter/test configuration.

## Fixed existing team code

- Nullable integer columns now accept fractional statistical/custom fills.
- Date parsing preserves ISO month/day order while supporting day-first input,
  including values entered into interactive date filters.
- Date detection no longer treats `candidate` as a date column.
- Text normalization preserves non-string cells in mixed-type columns.
- Normalized duplicate column names are rejected before ambiguous processing.
- SQLite readers use read-only connections and cannot create absent databases.
- Database creation runs only under `main`, loads actual sample sales, and refuses
  to overwrite a database; importing the module no longer writes files.
- Removed a skipped negative test that incorrectly classified mode as unsupported.
- Replaced print-only standardization scripts with collected assertions.

## Organized and simplified

- Consolidated duplicated menus and orchestration into `common/prompts.py` and
  `common/app.py`; both original module entry points remain available.
- Reduced each `main.py` to a small launcher. Shared validation, rendering, and
  command-line I/O do not mix the independent processing implementations.
- Removed unused `output.py` helpers, empty `fp_utils.py`, empty settings, and empty
  test placeholder after replacing their roles or confirming no callers remained.
- Normalized Python formatting/imports, removed decorative separators and excessive
  blank lines, and ignored IDE metadata. Existing team cleaning and transformation
  algorithms were retained and corrected rather than replaced wholesale.
- Rewrote README and added a comparison/presentation guide and requirement checklist.

## Added demonstration and verification tools

- Saved `config/demo.json`, batch CLI, JSON report, CSV results, and PNG exports.
- Interactive analysis and optional trend-chart saving.
- Output-directory collision protection for batch exports.
- `scripts/compare.py` verifies equivalent outputs and measures repeated runs.
- Added unit/regression tests for analysis and cleaning, full pipeline tests,
  real CSV/JSON/SQLite round-trips, batch charts, interactive smoke tests, and errors.

The implementation targets every listed Task 1 requirement,
plus optional visualization. Additional bonus suggestions are in `submission.md`.

## Final verification

- Python 3.14.4, pandas 3.1.2: **118 tests passed**, no skips.
- Five pandas deprecation warnings concern imperative in-place `dropna`; see the
  compatibility note in `submission.md`.
- `ruff check .`, `ruff format --check .`, and `git diff --check` passed.
- Ran both CSV demos and a populated SQLite demo, including PNG generation.
- Visually inspected the generated trend chart.
- Compared 800 rows across three runs: equivalent results confirmed; median core
  time was approximately 0.108 seconds functional and 0.110 seconds imperative
  in this environment. These are observations, not performance guarantees.
- Example artifacts are in ignored `output/functional`, `output/imperative`, and
  `output/sqlite-demo`; choose new output names to rerun without overwriting them.
