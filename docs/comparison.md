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
2. Run the saved demo through both entry points. Open processed CSV, aggregation,
   JSON report, and the two PNG charts.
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
