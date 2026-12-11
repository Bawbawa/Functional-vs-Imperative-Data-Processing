import importlib

import pandas as pd
import pytest


@pytest.mark.parametrize("paradigm", ["functional", "imperative"])
def test_fractional_mean_fills_nullable_integer(paradigm):
    module = importlib.import_module(f"{paradigm}.missing_values")
    data = pd.DataFrame({"x": pd.Series([1, 2, None], dtype="Int64")})
    result = module.fill_column(data, "x", "mean")
    assert result["x"].tolist() == [1.0, 2.0, 1.5]


@pytest.mark.parametrize("paradigm", ["functional", "imperative"])
def test_standardization_preserves_non_date_names_and_mixed_values(paradigm):
    module = importlib.import_module(f"{paradigm}.standardization")
    data = pd.DataFrame({"candidate": [" Alice ", "BOB"], "mixed": [" A ", 42]})
    result = module.standardize_dataset(data)
    assert result["candidate"].tolist() == ["alice", "bob"]
    assert result["mixed"].tolist() == ["a", 42]


@pytest.mark.parametrize("paradigm", ["functional", "imperative"])
def test_normalization_rejects_duplicate_column_names(paradigm):
    module = importlib.import_module(f"{paradigm}.standardization")
    with pytest.raises(ValueError, match="Duplicate"):
        module.standardize_dataset(pd.DataFrame([[1, 2]], columns=["Sales", " sales "]))


@pytest.mark.parametrize("paradigm", ["functional", "imperative"])
def test_date_filter_value_preserves_iso_month(paradigm):
    transform = importlib.import_module(f"{paradigm}.transform")
    dates = pd.Series(pd.to_datetime(["2026-02-01"]))
    assert transform.parse_condition_value(dates, "2026-02-01") == dates.iloc[0]
