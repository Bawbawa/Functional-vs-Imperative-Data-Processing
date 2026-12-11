"""Sequential pipeline with explicit mutable working state and no I/O."""

from common.validation import validate_pipeline_spec

from .analysis import correlation, summarize, trend
from .missing_values import analyze_missing_values, apply_column_strategies, apply_global_action
from .standardization import standardize_dataset
from .transform import transform_dataset


def run_pipeline(dataset, spec):
    validate_pipeline_spec(spec)
    working = dataset.copy(deep=True)
    if spec.get("standardize", True):
        working = standardize_dataset(working)
    missing_before = analyze_missing_values(working)["total_missing"]
    missing = spec.get("missing")
    if isinstance(missing, str):
        working = apply_global_action(working, missing)
    elif missing:
        working = apply_column_strategies(working, missing)
    working, aggregation = transform_dataset(working, spec)
    analysis = spec.get("analysis", {})
    result = {"data": working, "aggregation": aggregation}
    result["summary"] = summarize(working, analysis.get("columns", []))
    result["correlation"] = None
    if analysis.get("correlation"):
        result["correlation"] = correlation(working, *analysis["correlation"])
    result["trend"] = None
    if analysis.get("trend"):
        result["trend"] = trend(working, **analysis["trend"])
    result["quality"] = {
        "input_rows": len(dataset),
        "output_rows": len(working),
        "missing_before": missing_before,
        "missing_after": analyze_missing_values(working)["total_missing"],
    }
    return result
