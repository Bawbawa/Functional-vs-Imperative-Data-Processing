import importlib

import pandas as pd
import pytest


@pytest.fixture(params=["functional", "imperative"])
def analysis(request):
    return importlib.import_module(f"{request.param}.analysis")


def test_statistics_and_input_preservation(analysis):
    data = pd.DataFrame({"sales": [1.0, 2.0, 3.0, None]})
    original = data.copy(deep=True)
    result = analysis.summarize(data, ["sales"])["sales"]
    assert result == {
        "count": 3,
        "mean": 2.0,
        "median": 2.0,
        "variance": 1.0,
        "min": 1.0,
        "max": 3.0,
    }
    pd.testing.assert_frame_equal(data, original)


def test_empty_singleton_and_nonfinite(analysis):
    data = pd.DataFrame({"x": [float("inf"), None], "y": [4.0, None]})
    assert analysis.summarize(data, ["x"])["x"]["mean"] is None
    assert analysis.summarize(data, ["y"])["y"]["variance"] is None


def test_pairwise_correlation(analysis):
    data = pd.DataFrame({"x": [1.0, 2.0, 3.0, None], "y": [2.0, 4.0, 6.0, 100.0]})
    assert analysis.correlation(data, "x", "y") == pytest.approx(1.0)
    assert analysis.correlation(pd.DataFrame({"x": [1.0, 1.0]}), "x", "x") is None


def test_monthly_trend_is_sorted(analysis):
    data = pd.DataFrame(
        {
            "date": pd.to_datetime(["2026-02-01", "2026-01-02", "2026-01-03"]),
            "sales": [9.0, 2.0, 3.0],
        }
    )
    result = analysis.trend(data, "date", "sales")
    assert result["period"].tolist() == ["2026-01", "2026-02"]
    assert result["total"].tolist() == [5.0, 9.0]


def test_invalid_analysis_column(analysis):
    with pytest.raises(ValueError):
        analysis.summarize(pd.DataFrame({"x": ["text"]}), ["x"])
