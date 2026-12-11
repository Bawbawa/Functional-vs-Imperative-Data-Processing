"""Stage runner, measurements, scaling, and the per-paradigm complexity tables."""

import json
import tracemalloc
from pathlib import Path

import pandas as pd
import pytest

from application.comparison import compare_results
from application.profiling import (
    STAGE_LABELS,
    growth_exponent,
    measure_scaling,
    profile_style,
    run_stages,
)
from bootstrap import create_processing_style, create_repository
from presentation.web import to_json_value

SALES = create_repository(Path("tests/fixtures/sales.csv")).read()
DEMO = json.loads(Path("config/demo.json").read_text(encoding="utf-8"))
PARADIGMS = ("functional", "imperative")


@pytest.mark.parametrize("paradigm", PARADIGMS)
@pytest.mark.parametrize(
    "spec",
    [
        DEMO,
        {"standardize": False, "missing": "remove_rows"},
        {"missing": "remove_empty_columns", "analysis": {"columns": ["sales"]}},
        {"missing": "remove_columns"},
        {},
    ],
)
def test_staged_run_matches_the_real_pipeline_and_keeps_input(paradigm, spec):
    style = create_processing_style(paradigm)
    original = SALES.copy(deep=True)
    staged = run_stages(style, SALES, spec)
    assert compare_results(staged, style.pipeline(SALES, spec)) == []
    pd.testing.assert_frame_equal(SALES, original)


@pytest.mark.parametrize("paradigm", PARADIGMS)
def test_profile_reports_every_stage_in_pipeline_order(paradigm):
    profile = profile_style(create_processing_style(paradigm), SALES, DEMO, target_seconds=0.05)
    stages = [entry["stage"] for entry in profile["stages"]]
    assert stages == [stage for stage in STAGE_LABELS if stage in stages]
    assert {"standardize", "missing", "filter", "compute", "aggregate", "trend"} <= set(stages)
    assert all(entry["seconds"] > 0 for entry in profile["stages"])
    assert profile["peak_bytes"] > 0
    assert profile["repeats"] >= 1
    assert not tracemalloc.is_tracing()


def test_profile_leaves_an_outer_trace_running():
    tracemalloc.start()
    try:
        profile_style(create_processing_style("functional"), SALES, {}, target_seconds=0.01)
        assert tracemalloc.is_tracing()
    finally:
        tracemalloc.stop()


def test_growth_exponent_recovers_known_powers():
    sizes = [100, 200, 400, 800]
    assert growth_exponent(sizes, [3 * n for n in sizes]) == pytest.approx(1.0)
    assert growth_exponent(sizes, [n * n for n in sizes]) == pytest.approx(2.0)
    assert growth_exponent(sizes[:2], [1, 2]) is None


def test_scaling_uses_whole_copies_and_reports_growth():
    styles = {name: create_processing_style(name) for name in PARADIGMS}
    scaling = measure_scaling(styles, SALES, DEMO, budget_seconds=8, min_rows=16, max_sizes=3)
    rows = [point["rows"] for point in scaling["points"]]
    assert rows[0] == 16 and all(r % len(SALES) == 0 for r in rows)
    assert all(b == 2 * a for a, b in zip(rows, rows[1:]))
    for name in PARADIGMS:
        assert set(scaling["growth"][name]) == {"time", "memory", "stages"}
        assert set(scaling["growth"][name]["stages"]) == set(scaling["stages"])
    json.dumps(to_json_value(scaling), allow_nan=False)


def test_scaling_rejects_empty_dataset():
    styles = {"functional": create_processing_style("functional")}
    with pytest.raises(ValueError, match="no rows"):
        measure_scaling(styles, SALES.iloc[0:0], {})


@pytest.mark.parametrize("paradigm", PARADIGMS)
def test_each_paradigm_documents_every_stage(paradigm):
    complexity = create_processing_style(paradigm).complexity
    assert set(STAGE_LABELS) | {"missing_remove"} <= set(complexity)
    for entry in complexity.values():
        assert entry["technique"] and entry["time"].startswith("O(")
        assert entry["space"].startswith("O(")


def test_complexity_tables_flag_the_immutability_cost_of_filling():
    functional = create_processing_style("functional").complexity
    imperative = create_processing_style("imperative").complexity
    assert functional["missing"]["time"].startswith("O(f·n·m)")
    assert imperative["missing"]["time"].startswith("O(n·m + f·n)")
    # Same Big-O for filtering; only the loop's constant factor differs.
    assert functional["filter"]["time"].split(":")[0] == imperative["filter"]["time"].split(":")[0]
    assert functional["quality"]["space"].startswith("O(n·m)")


def test_null_analysis_is_a_readable_error():
    from common.validation import validate_pipeline_spec

    with pytest.raises(ValueError, match="'analysis' must be a mapping"):
        validate_pipeline_spec({"analysis": None})


def test_scaling_refuses_datasets_too_large_for_its_budget():
    styles = {"functional": create_processing_style("functional")}
    with pytest.raises(ValueError, match="up to 16 rows"):
        measure_scaling(styles, pd.concat([SALES] * 3, ignore_index=True), {}, max_base_rows=16)
    with pytest.raises(ValueError, match="over the 0 s limit"):
        measure_scaling(styles, SALES, DEMO, budget_seconds=0.0001)
