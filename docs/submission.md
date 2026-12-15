# Project 1 submission checklist

Source: supplied “Tasks Ideas”, Concepts of Programming Languages, Fall 2026–2027,
Task 1, “Functional Data Processing Pipeline”. Visualization is marked optional.

## Evaluation sheet (15 marks)

| Criterion | Marks | Evidence |
|---|---|---|
| Imperative implementation | 3.5 | `imperative/` processing core |
| Pure functional implementation | 3.5 | `functional/` processing core (see `comparison.md` on purity) |
| Strengths & weaknesses PDF (1–2 pages) | 3 | [`strengths-weaknesses.pdf`](strengths-weaknesses.pdf), source `strengths-weaknesses.html` |
| GUI to run the program | 2 | Web app: `python -m webapp` |
| Individual evaluation | 3 | Oral; prepare with “Questions everyone on the team should answer” in `comparison.md` |

| PDF requirement | Implemented evidence |
|---|---|
| Implement the task twice | Separate `functional` and `imperative` processing modules |
| Load CSV, JSON, or databases | All three supported; file round-trip tests |
| Handle missing data | Default/custom fills, statistical fills, removal options |
| Standardize dates/precision | Date parsing, normalized names/text, rounding |
| Filter rows | Six comparisons with AND semantics |
| Compute columns | Arithmetic and time-ordered, optionally grouped percentage growth |
| Aggregate by key | Sum, mean, count, min, max |
| Mean, median, variance | Both implementations; hand-calculated expected-value tests |
| Trend or correlation | Both implemented: chronological totals and Pearson correlation |
| Optional visualization | Bar aggregation chart and chronological line chart: PNG files from batch `--charts` and the interactive menus, plus interactive SVG charts in the web app |
| Save/display results | CSV/JSON/SQLite repositories, console summaries, batch JSON report |

## Defined behavior and limits

- Names are trimmed, lowercased, and spaces become underscores. Colliding names
  raise an error. Text is trimmed/lowercased; numbers in mixed columns are preserved.
- Date columns have a `date`, `time`, or `timestamp` token separated by underscores
  or spaces. Arbitrary names such as `candidate` are not treated as dates. Year-first
  dates retain ISO meaning; ambiguous non-ISO dates are day-first. Invalid dates
  become missing so the cleaning stage can handle them. Timezone normalization is
  not part of this project; use consistent timezone-free dates in a dataset.
- Precision normalization rounds existing floating-point columns to two decimals.
  Computed/filled values are not automatically re-rounded; growth is rounded to two.
- All-empty mean/median/mode fills raise an error: use a default/custom value.
  Fractional fills promote nullable integers instead of failing or truncating.
- The quality report counts missing cells after transformation, including expected
  first-observation growth gaps; `missing_after` can exceed `missing_before` even
  when cleaning filled every original gap.
- Statistics ignore missing and nonfinite values. Sample variance requires at least
  two values. Undefined statistics/correlation become JSON `null`, not fabricated zero.
- Correlation uses only complete finite pairs. Constant series have undefined correlation.
- Growth follows stable chronological ordering, preserves original row positions,
  and resets for each group. First observations are missing. Division by zero keeps
  IEEE semantics (infinity or NaN), and statistical summaries exclude infinities.
- Aggregation omits missing keys and missing numeric observations. Empty sums are
  zero; empty means/min/max are missing. Trend omits unobserved periods rather than
  inventing zero sales. Everything operates in memory; huge/out-of-core datasets
  and nested JSON records are outside scope.
- Batch output uses a new directory and refuses existing paths. Programmatic repository writers
  write the explicitly requested target; callers must choose a safe destination.
- pandas 3.1 emits deprecation warnings for the imperative in-place removal API;
  behavior is tested and dependencies exclude pandas 4, where that API may change.

## Extras already implemented

These are potential bonus material, not promised marks:

1. Both optional chart types with portable PNG exports.
2. Both trend analysis and correlation (the PDF permits either).
3. All three input formats, rather than only one source type.
4. Reusable JSON configuration and repeatable command-line demos.
5. Row/missing-value quality report with every batch run.
6. Automated equivalence, non-mutation, edge-case, file, and CLI tests.
7. Repository architecture with segregated interfaces, dependency injection,
   interchangeable processing strategies, and architecture-boundary tests.
8. Repeated timing experiment with explicit limitations and correctness checks.
9. Local web app (`python -m webapp`): configure the pipeline in a browser, run both
   implementations on the same data, see whether they agree and their timings,
   explore interactive bar/line charts, and download the processed CSV and the
   configuration for the CLI. Its **Compare paradigms** tab measures each stage's
   time and memory, shows each stage's Big-O and the technique behind it, and runs
   a scaling test (see `docs/comparison.md`).

## Further bonus ideas, in priority order

1. **Property-based testing:** generate random schemas, null patterns, duplicated
   indices, and numeric data; compare both implementations and preserve failing seeds.
   This directly strengthens the paradigm comparison.
2. **Performance study:** test several dataset sizes and null rates, report median
   time plus peak memory, and plot scaling. Separate parsing time from core work.
3. **Data-quality audit:** count invalid dates, nonfinite calculations, duplicates,
   and rejected rows, with reasons and an optional rejected-record export.
4. **Streaming extension:** CSV chunks and incremental aggregation to demonstrate
   memory/performance trade-offs. Explain that exact median needs extra storage.
5. **A genuinely immutable core in a functional language:** a small Haskell/F#
   comparison could strengthen the theory discussion if the TA values it; this is
   extra scope, not necessary under the PDF's any-language rule.

Ask the TA which of these earns credit before spending presentation time on them.
In the presentation, use the web app to show the result, but spend most of the time
explaining and defending the two processing cores. The UI is a thin adapter over
them, not the subject of the project.
