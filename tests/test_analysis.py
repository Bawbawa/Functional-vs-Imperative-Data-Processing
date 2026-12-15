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
        "std_dev": 1.0,
        "min": 1.0,
        "p25": 1.5,
        "p75": 2.5,
        "max": 3.0,
    }
    pd.testing.assert_frame_equal(data, original)


def test_empty_singleton_and_nonfinite(analysis):
    data = pd.DataFrame({"x": [float("inf"), None], "y": [4.0, None]})
    assert analysis.summarize(data, ["x"])["x"]["mean"] is None
    assert analysis.summarize(data, ["y"])["y"]["variance"] is None


def test_standard_deviation_and_quartiles(analysis):
    data = pd.DataFrame({"x": [2.0, 4.0, 4.0, 4.0, 5.0, 5.0, 7.0, 9.0]})
    result = analysis.summarize(data, ["x"])["x"]
    assert result["std_dev"] == pytest.approx(2.13808993529939)
    assert result["std_dev"] ** 2 == pytest.approx(result["variance"])
    assert result["p25"] == pytest.approx(4.0)
    assert result["p75"] == pytest.approx(5.5)


def test_quartiles_interpolate_between_ranks(analysis):
    result = analysis.summarize(pd.DataFrame({"x": [4.0, 1.0, 3.0, 2.0]}), ["x"])["x"]
    assert result["p25"] == pytest.approx(1.75)
    assert result["p75"] == pytest.approx(3.25)


def test_single_value_has_quartiles_but_no_spread(analysis):
    result = analysis.summarize(pd.DataFrame({"x": [5.0]}), ["x"])["x"]
    assert result["std_dev"] is None
    assert result["p25"] == result["p75"] == 5.0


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
