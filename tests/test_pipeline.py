import importlib
from copy import deepcopy

import pandas as pd
import pytest


@pytest.mark.parametrize("paradigm", ["functional", "imperative"])
def test_complete_pipeline(paradigm):
    run = importlib.import_module(f"{paradigm}.pipeline").run_pipeline
    data = pd.DataFrame(
        {
            " Date ": ["2026-01-01", "2026-02-01", "2026-03-01"],
            "Sales": [100.0, None, 300.0],
            "Region": [" A ", "A", "B"],
        }
    )
    spec = {
        "missing": {"sales": {"strategy": "mean"}},
        "filters": [{"column": "sales", "operator": ">", "value": 100}],
        "computed_columns": [
            {"type": "arithmetic", "name": "double", "left": "sales", "operator": "*", "right": 2}
        ],
        "aggregation": {"group_by": "region", "column": "sales", "function": "sum"},
        "analysis": {
            "columns": ["sales"],
            "correlation": ["sales", "double"],
            "trend": {"date": "date", "column": "sales"},
        },
    }
    original, original_spec = data.copy(deep=True), deepcopy(spec)
    result = run(data, spec)
    assert result["data"]["double"].tolist() == [400.0, 600.0]
    assert result["summary"]["sales"]["mean"] == 250.0
    assert result["correlation"] == pytest.approx(1)
    assert result["aggregation"]["sum_sales"].tolist() == [200.0, 300.0]
    assert result["trend"]["total"].tolist() == [200.0, 300.0]
    assert result["quality"]["input_rows"] == 3
    assert result["quality"]["output_rows"] == 2
    pd.testing.assert_frame_equal(data, original)
    assert spec == original_spec


@pytest.mark.parametrize("paradigm", ["functional", "imperative"])
def test_pipeline_empty_and_drop(paradigm):
    run = importlib.import_module(f"{paradigm}.pipeline").run_pipeline
    result = run(pd.DataFrame({"sales": [None]}), {"missing": "remove_rows"})
    assert result["data"].empty
    assert result["quality"]["output_rows"] == 0
