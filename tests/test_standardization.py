import importlib

import pandas as pd
import pytest


@pytest.mark.parametrize("paradigm", ["functional", "imperative"])
def test_standardization_values_and_input_preservation(paradigm):
    standardize = importlib.import_module(f"{paradigm}.standardization").standardize_dataset
    data = pd.DataFrame(
        {
            " Customer Name ": [" Alice ", "BOB"],
            "Salary": [1.567, 2.789],
            "Order Date": ["2026-02-01", "03/02/2026"],
        }
    )
    original = data.copy(deep=True)
    result = standardize(data)
    assert result.columns.tolist() == ["customer_name", "salary", "order_date"]
    assert result["customer_name"].tolist() == ["alice", "bob"]
    assert result["salary"].tolist() == [1.57, 2.79]
    assert result["order_date"].tolist() == [pd.Timestamp("2026-02-01"), pd.Timestamp("2026-02-03")]
    pd.testing.assert_frame_equal(data, original)


def test_both_versions_standardize_fixture_identically():
    from functional.standardization import standardize_dataset as functional
    from imperative.standardization import standardize_dataset as imperative

    data = pd.read_csv("tests/fixtures/sales.csv")
    pd.testing.assert_frame_equal(functional(data), imperative(data))
