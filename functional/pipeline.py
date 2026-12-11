"""Pure pipeline: (DataFrame, specification) -> results, with no I/O."""

from common.validation import validate_pipeline_spec

from .analysis import correlation, summarize, trend
from .missing_values import analyze_missing_values, apply_column_strategies, apply_global_action
from .standardization import standardize_dataset
from .transform import transform_dataset


def _clean(dataset, missing):
    if isinstance(missing, str):
        return apply_global_action(dataset, missing)
    return apply_column_strategies(dataset, missing) if missing else dataset


def run_pipeline(dataset, spec):
    validate_pipeline_spec(spec)
    standardized = (
        standardize_dataset(dataset) if spec.get("standardize", True) else dataset.copy(deep=True)
    )
    cleaned = _clean(standardized, spec.get("missing"))
    data, aggregation = transform_dataset(cleaned, spec)
    analysis = spec.get("analysis", {})
    pair, time = analysis.get("correlation"), analysis.get("trend")
    return {
        "data": data,
        "aggregation": aggregation,
        "summary": summarize(data, analysis.get("columns", ())),
        "correlation": correlation(data, *pair) if pair else None,
        "trend": trend(data, **time) if time else None,
        "quality": {
            "input_rows": len(dataset),
            "output_rows": len(data),
            "missing_before": analyze_missing_values(standardized)["total_missing"],
            "missing_after": analyze_missing_values(data)["total_missing"],
        },
    }
