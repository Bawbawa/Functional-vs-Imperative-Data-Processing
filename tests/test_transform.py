import math

import pandas as pd
import pytest

from functional import transform as fp
from functional.standardization import standardize_dataset
from imperative import transform as ip


def sample_dataset():
    """Return a fresh sales dataset with a missing value in each key column."""
    return pd.DataFrame(
        {
            "region": ["Cairo", "Giza", "Cairo", "Alexandria", None, "Giza"],
            "product": ["Laptop", "Mouse", "Monitor", "Laptop", "Mouse", "Desk"],
            "sales": [1500.0, 100.0, 800.0, 2500.0, 300.0, None],
            "cost": [1000.0, 60.0, 500.0, 2000.0, 150.0, 90.0],
            "quantity": [1, 4, 2, 3, 5, 1],
            "order_date": pd.to_datetime(
                [
                    "2026-01-05",
                    "2026-01-02",
                    "2026-01-01",
                    "2026-01-04",
                    "2026-01-03",
                    "2026-01-06",
                ]
            ),
        }
    )


def run_both(function_name, *args):
    """Run the same operation on independent copies with both paradigms."""
    dataset = sample_dataset()
    fp_result = getattr(fp, function_name)(dataset.copy(deep=True), *args)
    ip_result = getattr(ip, function_name)(dataset.copy(deep=True), *args)
    return fp_result, ip_result


# ============================================================
# 1. FILTER ROWS
# ============================================================


def test_filter_single_condition_matches_sales_greater_than_1000():
    conditions = [{"column": "sales", "operator": ">", "value": 1000}]

    fp_result, ip_result = run_both("filter_rows", conditions)

    pd.testing.assert_frame_equal(fp_result, ip_result)
    assert fp_result.index.tolist() == [0, 3]


def test_filter_conditions_are_combined_with_and():
    conditions = [
        {"column": "region", "operator": "==", "value": "Cairo"},
        {"column": "quantity", "operator": ">=", "value": 2},
    ]

    fp_result, ip_result = run_both("filter_rows", conditions)

    pd.testing.assert_frame_equal(fp_result, ip_result)
    assert fp_result["product"].tolist() == ["Monitor"]


def test_filter_missing_values_never_match():
    conditions = [{"column": "region", "operator": "!=", "value": "Cairo"}]

    fp_result, ip_result = run_both("filter_rows", conditions)

    pd.testing.assert_frame_equal(fp_result, ip_result)
    assert fp_result.index.tolist() == [1, 3, 5]


def test_filter_on_dates():
    value = pd.Timestamp("2026-01-04")
    conditions = [{"column": "order_date", "operator": "<", "value": value}]

    fp_result, ip_result = run_both("filter_rows", conditions)

    pd.testing.assert_frame_equal(fp_result, ip_result)
    assert fp_result.index.tolist() == [1, 2, 4]


def test_filter_without_conditions_keeps_every_row():
    fp_result, ip_result = run_both("filter_rows", [])

    pd.testing.assert_frame_equal(fp_result, ip_result)
    pd.testing.assert_frame_equal(fp_result, sample_dataset())


@pytest.mark.parametrize("module", [fp, ip])
def test_filter_rejects_unknown_column_and_operator(module):
    with pytest.raises(ValueError):
        module.filter_rows(sample_dataset(), [{"column": "x", "operator": ">", "value": 1}])

    with pytest.raises(ValueError):
        module.filter_rows(
            sample_dataset(),
            [{"column": "sales", "operator": "=>", "value": 1}],
        )


def test_functional_filter_does_not_mutate_input():
    dataset = sample_dataset()
    fp.filter_rows(dataset, [{"column": "sales", "operator": ">", "value": 1}])
    pd.testing.assert_frame_equal(dataset, sample_dataset())


def test_imperative_column_steps_modify_input_in_place():
    dataset = sample_dataset()
    ip.add_arithmetic_column(dataset, "profit", "sales", "-", "cost")
    ip.add_growth_column(dataset, "sales_growth", "sales")
    assert {"profit", "sales_growth"} <= set(dataset.columns)


# ============================================================
# 2. COMPUTED COLUMNS
# ============================================================


@pytest.mark.parametrize(
    "symbol, right",
    [
        ("-", "cost"),
        ("+", "cost"),
        ("*", 1.14),
        ("/", "quantity"),
    ],
)
def test_arithmetic_column(symbol, right):
    fp_result, ip_result = run_both("add_arithmetic_column", "result", "sales", symbol, right)

    pd.testing.assert_frame_equal(fp_result, ip_result)
    assert "result" in fp_result.columns


def test_arithmetic_profit_values():
    fp_result, _ = run_both("add_arithmetic_column", "profit", "sales", "-", "cost")

    assert fp_result["profit"].tolist()[:5] == [500.0, 40.0, 300.0, 500.0, 150.0]
    assert math.isnan(fp_result["profit"].iloc[5])


def test_growth_in_current_row_order():
    fp_result, ip_result = run_both("add_growth_column", "sales_growth", "sales")

    pd.testing.assert_frame_equal(fp_result, ip_result)

    growth = fp_result["sales_growth"].tolist()
    assert math.isnan(growth[0])
    assert growth[1:5] == [-93.33, 700.0, 212.5, -88.0]
    assert math.isnan(growth[5])


def test_growth_ordered_by_date():
    fp_result, ip_result = run_both("add_growth_column", "sales_growth", "sales", "order_date")

    pd.testing.assert_frame_equal(fp_result, ip_result)

    # Date order: Monitor 800, Mouse 100, Mouse 300, Laptop 2500,
    # Laptop 1500, Desk missing. Row order of the result is unchanged.
    assert fp_result.index.tolist() == list(range(6))
    assert math.isnan(fp_result.loc[2, "sales_growth"])
    assert fp_result.loc[1, "sales_growth"] == -87.5
    assert fp_result.loc[4, "sales_growth"] == 200.0
    assert fp_result.loc[0, "sales_growth"] == -40.0


def test_growth_grouped_by_region():
    fp_result, ip_result = run_both(
        "add_growth_column", "sales_growth", "sales", "order_date", "region"
    )

    pd.testing.assert_frame_equal(fp_result, ip_result)

    # Cairo: 800 (Jan 1) -> 1500 (Jan 5)
    assert math.isnan(fp_result.loc[2, "sales_growth"])
    assert fp_result.loc[0, "sales_growth"] == 87.5
    # Missing region key has no growth.
    assert math.isnan(fp_result.loc[4, "sales_growth"])


def test_growth_from_zero_matches_between_paradigms():
    dataset = pd.DataFrame({"sales": [0.0, 10.0, 0.0, 0.0, -5.0]})

    fp_result = fp.add_growth_column(dataset.copy(), "g", "sales")
    ip_result = ip.add_growth_column(dataset.copy(), "g", "sales")

    pd.testing.assert_frame_equal(fp_result, ip_result)


def test_compute_columns_applies_specs_in_order():
    specs = [
        {"type": "arithmetic", "name": "profit", "left": "sales", "operator": "-", "right": "cost"},
        {"type": "growth", "name": "profit_growth", "column": "profit", "order_by": "order_date"},
    ]

    fp_result, ip_result = run_both("compute_columns", specs)

    pd.testing.assert_frame_equal(fp_result, ip_result)
    assert {"profit", "profit_growth"} <= set(fp_result.columns)


@pytest.mark.parametrize("module", [fp, ip])
def test_growth_rejects_text_column(module):
    with pytest.raises(ValueError):
        module.add_growth_column(sample_dataset(), "g", "region")


# ============================================================
# 3. AGGREGATION
# ============================================================


@pytest.mark.parametrize("function", ["sum", "mean", "count", "min", "max"])
def test_aggregate_matches_between_paradigms(function):
    fp_result, ip_result = run_both("aggregate", "region", "sales", function)

    pd.testing.assert_frame_equal(fp_result, ip_result, check_dtype=False)
    assert fp_result["region"].tolist() == ["Alexandria", "Cairo", "Giza"]


def test_total_sales_per_region():
    fp_result, _ = run_both("aggregate", "region", "sales", "sum")

    assert fp_result.columns.tolist() == ["region", "sum_sales"]
    assert fp_result["sum_sales"].tolist() == [2500.0, 2300.0, 100.0]


def test_count_ignores_missing_values():
    fp_result, _ = run_both("aggregate", "region", "sales", "count")
    assert fp_result["count_sales"].tolist() == [1, 2, 1]


@pytest.mark.parametrize("module", [fp, ip])
def test_aggregate_rejects_numeric_function_on_text(module):
    with pytest.raises(ValueError):
        module.aggregate(sample_dataset(), "region", "product", "sum")


# ============================================================
# 4. FULL STAGE
# ============================================================

SPEC = {
    "filters": [{"column": "sales", "operator": ">=", "value": 300}],
    "computed_columns": [
        {"type": "arithmetic", "name": "profit", "left": "sales", "operator": "-", "right": "cost"},
        {"type": "growth", "name": "sales_growth", "column": "sales", "order_by": "order_date"},
    ],
    "aggregation": {"group_by": "region", "column": "profit", "function": "sum"},
}


def test_transform_dataset_matches_and_preserves_input():
    dataset = sample_dataset()

    fp_rows, fp_summary = fp.transform_dataset(dataset, SPEC)
    ip_rows, ip_summary = ip.transform_dataset(dataset, SPEC)

    pd.testing.assert_frame_equal(fp_rows, ip_rows)
    pd.testing.assert_frame_equal(fp_summary, ip_summary, check_dtype=False)
    pd.testing.assert_frame_equal(dataset, sample_dataset())

    assert fp_rows.index.tolist() == [0, 2, 3, 4]
    assert fp_summary["sum_profit"].tolist() == [500.0, 800.0]


def test_transform_without_aggregation_returns_none():
    _, fp_summary = fp.transform_dataset(sample_dataset(), {"filters": []})
    _, ip_summary = ip.transform_dataset(sample_dataset(), {"filters": []})

    assert fp_summary is None and ip_summary is None


def test_transform_on_standardized_fixture():
    """Nullable dtypes from standardization behave the same in both."""
    dataset = standardize_dataset(pd.read_csv("tests/fixtures/sales.csv"))

    spec = {
        "filters": [
            {
                "column": "sales",
                "operator": ">",
                "value": fp.parse_condition_value(dataset["sales"], "150"),
            }
        ],
        "computed_columns": [
            {
                "type": "arithmetic",
                "name": "unit_price",
                "left": "sales",
                "operator": "/",
                "right": "quantity",
            },
            {"type": "growth", "name": "sales_growth", "column": "sales", "order_by": "order_date"},
        ],
        "aggregation": {"group_by": "region", "column": "sales", "function": "mean"},
    }

    fp_rows, fp_summary = fp.transform_dataset(dataset, spec)
    ip_rows, ip_summary = ip.transform_dataset(dataset, spec)

    pd.testing.assert_frame_equal(fp_rows, ip_rows)
    pd.testing.assert_frame_equal(fp_summary, ip_summary, check_dtype=False)


def test_duplicate_index_matches_between_paradigms():
    dataset = sample_dataset()
    dataset.index = [0, 0, 1, 1, 2, 2]

    fp_rows, fp_summary = fp.transform_dataset(dataset, SPEC)
    ip_rows, ip_summary = ip.transform_dataset(dataset, SPEC)

    pd.testing.assert_frame_equal(fp_rows, ip_rows)
    pd.testing.assert_frame_equal(fp_summary, ip_summary, check_dtype=False)

    grouped = {**SPEC["computed_columns"][1], "group_by": "region"}
    pd.testing.assert_frame_equal(
        fp.compute_columns(dataset, [grouped]),
        ip.compute_columns(dataset.copy(deep=True), [grouped]),
    )


@pytest.mark.parametrize("module", [fp, ip])
def test_parse_condition_value(module):
    dataset = sample_dataset()

    assert module.parse_condition_value(dataset["sales"], "1000") == 1000.0
    assert module.parse_condition_value(dataset["region"], "Cairo") == "Cairo"
    assert module.parse_condition_value(dataset["order_date"], "05/01/2026") == pd.Timestamp(
        "2026-01-05"
    )

    with pytest.raises(ValueError):
        module.parse_condition_value(dataset["sales"], "abc")

    with pytest.raises(ValueError):
        module.parse_condition_value(dataset["order_date"], "not a date")
