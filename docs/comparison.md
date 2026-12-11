# Explaining the two paradigms

Both implementations solve the same task. Storage is shared through repository
contracts; neither processing core imports the database or file adapters. The comparison concerns the processing
core; input, output, menus, and plotting necessarily have side effects and are shared.

| Concept | Functional | Imperative |
|---|---|---|
| Filtering | Compose boolean masks with `reduce` | Visit rows, test conditions, append positions |
| Computed columns | Return a new frame using `assign` | Assign columns to a working frame |
| Missing values | Reduce over transformations, preserving the caller's frame | Fill columns sequentially in place |
| Aggregation | Declarative `groupby` expression | Dictionaries track totals, counts, minima, maxima |
| Statistics | Map data into independent summaries using statistical functions | Sort values and accumulate sums/squared deviations |
| Correlation | Expressions over immutable tuples of deviations | Update numerator and denominator accumulators |
| Pipeline | Name intermediate values, return a result expression | Update working state and build a result dictionary |
| Testing | Same inputs produce equivalent outputs without mutation | Verify both computed values and intended mutation |

## Complexity and measured cost

Symbols: n rows, m columns, k filter conditions, f filled columns, c computed
columns, g groups, s statistics columns, p trend periods. The full per-stage
tables (technique, time, extra space) live next to the code in
`functional/complexity.py` and `imperative/complexity.py`, and the web app's
**Compare paradigms** tab shows them beside measured times and memory.

| Stage | Functional | Imperative | Same Big-O? |
|---|---|---|---|
| Standardize | O(n·m), new frame per step | O(n·m), working copy plus convert_dtypes frame | Yes |
| Fill missing values | **O(f·n·m)**: deep copy of the table per filled column | **O(n·m + f·n)**: fill in place | **No** (time and space) |
| Filter rows | O(k·n + n·m), compiled pandas masks | O(k·n + n·m), interpreted Python loop | Yes, very different constants |
| Compute columns | O(n) arithmetic; O(n log n + n·m) growth | same | Yes |
| Aggregate | O(n + g log g), space O(n + g) | O(n + g log g), space **O(g)** | Time yes, space no |
| Statistics | O(s·n log n), median sorts | O(s·n log n), sorted() | Yes |
| Correlation | O(n), five tuples | O(n), pairs only | Yes |
| Trend | O(n + p log p) | O(n + p log p) | Yes |

What the measurements show (Windows, Python 3.14, pandas 3.1; numbers vary):

- **Immutability has an asymptotic price here.** With n = 20,000 and m = 40,
  filling f = 1 → 40 columns took 9 → 293 ms functionally and 5 → 42 ms
  imperatively. The functional peak memory was ~5× the table (several full copies
  alive), and the imperative peak grew by one column array per filled column.
- **Same Big-O, different constants.** Filtering, computing growth, and
  aggregating are O(n) in both, but the functional version runs pandas' compiled
  loops while the imperative version runs a Python loop per row. At 3,200 rows,
  imperative filter, compute, and aggregate were about 34×, 10×, and 30× slower.
  In the scaling test the imperative loop stages grow about linearly, while the
  vectorized functional stages show no measurable growth up to ~800 rows.
- **Small data reverses it.** At 8 rows, every pandas call's fixed overhead
  dominates, so the functional stages are often slower. Asymptotic claims need
  larger inputs.
- **Shared code dominates the total.** Standardization is about 45–50% of a run
  on the 8-row sample and about 90% at 3,200 rows; most of it is date parsing in
  `common.validation.parse_date`, which both implementations call once per date
  cell. That is why whole-run times are close even though stages differ by 10–30×.
- **Functional is not always slower or faster.** `statistics.mean/median/variance`
  use exact arithmetic and lose to the imperative accumulator loops.

Measured growth (an exponent fitted on a log–log scale) is not Big-O: n and
n log n look alike at these sizes, and fixed overhead flattens small stages.

## What “pure functional” means here

The public functional processing functions do not read files, print, prompt,
consult changing external state, or mutate their supplied data/configuration.
They express work through composition, map/reduce, comprehensions, and returned
values. pandas objects are mutable, and pandas/standard-library internals are not
pure functional implementations. Some helpers build a private copy internally;
that local implementation detail has no caller-visible mutation. This is a
functional core in Python, not a language-enforced immutable system such as Haskell.

Do not claim pandas itself is purely functional. If the TA interprets “pure” as
requiring a functional language or prohibiting local mutation/library internals,
confirm that interpretation before submission. The PDF permits any language but
does not define that restriction.

## Five-minute demonstration

1. Show the PDF requirement checklist in `submission.md`.
2. Run `python -m webapp`, load `sales.csv`, press **Use demo settings**, then
   **Run both pipelines**: show the "Same results" check, the timings, and the two
   charts. Then open **Compare paradigms**: the fill row's "Different time" badge,
   and **Measure scaling** to show the imperative loops growing while the vectorized
   stages stay flat. (Or run the saved demo through both CLI entry points and open the
   processed CSV, aggregation, JSON report, and the two PNG charts.)
3. Explain one missing-value fill, one filter, unit price, and regional sales growth.
4. Compare `filter_rows`, `aggregate`, and `run_pipeline` side by side.
5. Run tests, then `python -m scripts.compare --copies 100 --repeats 3`.
6. Explain that equivalence is checked numerically, including floating-point tolerance.

## Questions everyone on the team should answer

- **Why isolate I/O?** File contents and user input change; pure transformations are
  deterministic and testable without those external dependencies.
- **Why not share all algorithms?** Then there would be only one implementation;
  separate cores demonstrate the paradigm differences.
- **Why copy at an imperative pipeline boundary?** To preserve user data while
  allowing mutation of internal working state.
- **Which variance?** Sample variance: squared deviations divided by n−1.
- **What does correlation mean?** Pearson's linear association, not causation.
- **Why can growth be missing?** There is no previous observation for the first
  row of a group. Zero baselines can produce infinity (see the behavior contract).
- **Is functional always faster?** No. Vectorized pandas and Python loops have
  different runtime overhead. This benchmark compares these implementations only.
- **Why is shared chart code acceptable?** Rendering is an output side effect,
  outside the two processing algorithms.
