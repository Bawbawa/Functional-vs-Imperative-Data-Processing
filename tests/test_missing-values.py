import pandas as pd
import pytest

from functional import missing_values as fp
from imperative import missing_values as ip


def sample_dataset():
    """Return a fresh dataset containing numerical and categorical nulls."""
    return pd.DataFrame({
        "sales": [10.0, 20.0, None, 40.0],
        "quantity": [1, None, 3, 3],
        "region": ["Cairo", None, "Giza", "Cairo"],
        "category": ["A", "B", None, "B"],
    })


def assert_frames_equal(fp_result, ip_result):
    """Compare results while checking values, indexes, columns, and dtypes."""
    pd.testing.assert_frame_equal(fp_result, ip_result)


# ============================================================
# 1. MISSING VALUE ANALYSIS
# ============================================================

def test_analyze_missing_values():
    dataset = sample_dataset()

    fp_result = fp.analyze_missing_values(dataset.copy(deep=True))
    ip_result = ip.analyze_missing_values(dataset.copy(deep=True))

    assert fp_result == ip_result
    assert fp_result["total_missing"] == 4
    assert fp_result["missing_per_column"] == {
        "sales": 1,
        "quantity": 1,
        "region": 1,
        "category": 1,
    }


def test_analyze_missing_values_empty_dataframe():
    dataset = pd.DataFrame(columns=["sales", "region"])

    assert fp.analyze_missing_values(dataset) == ip.analyze_missing_values(
        dataset.copy(deep=True)
    )


# ============================================================
# 2. COLUMN CLASSIFICATION
# ============================================================

@pytest.mark.parametrize(
    "series, expected",
    [
        (pd.Series([1, 2, None]), fp.NUMERICAL),
        (pd.Series([1.5, 2.5, None]), fp.NUMERICAL),
        (pd.Series(["A", "B", None]), fp.CATEGORICAL),
        (pd.Series([True, False, None]), fp.CATEGORICAL),
        (pd.Series(pd.to_datetime(["2026-01-01", None, "2026-01-03"])),
         fp.CATEGORICAL),
    ],
)
def test_classify_column_type(series, expected):
    assert fp.classify_column_type(series) == expected
    assert ip.classify_column_type(series.copy()) == expected


def test_get_missing_columns_by_type():
    dataset = sample_dataset()

    fp_result = fp.get_missing_columns_by_type(dataset)
    ip_result = ip.get_missing_columns_by_type(dataset)

    assert fp_result == ip_result
    assert set(fp_result[fp.NUMERICAL]) == {"sales", "quantity"}
    assert set(fp_result[fp.CATEGORICAL]) == {"region", "category"}


def test_get_missing_columns_by_type_without_missing_values():
    dataset = pd.DataFrame({
        "sales": [10, 20],
        "region": ["Cairo", "Giza"],
    })

    expected = {
        fp.NUMERICAL: (),
        fp.CATEGORICAL: (),
    }

    assert fp.get_missing_columns_by_type(dataset) == expected
    assert ip.get_missing_columns_by_type(dataset.copy(deep=True)) == expected


# ============================================================
# 3. CONFIGURATION BUILDING
# ============================================================

def test_build_column_configuration():
    strategy_info = {
        "strategy": "mean",
        "custom_value": None,
    }

    expected = {
        "sales": {
            "data_type": fp.NUMERICAL,
            "strategy": "mean",
            "custom_value": None,
        }
    }

    assert fp.build_column_configuration(
        "sales", fp.NUMERICAL, strategy_info
    ) == ip.build_column_configuration(
        "sales", ip.NUMERICAL, strategy_info
    ) == expected


def test_build_global_configuration():
    missing_columns = {
        fp.NUMERICAL: ("sales", "quantity"),
        fp.CATEGORICAL: ("region",),
    }

    strategies = {
        fp.NUMERICAL: {"strategy": "mean"},
        fp.CATEGORICAL: {"strategy": "mode"},
    }

    fp_result = fp.build_global_configuration(missing_columns, strategies)
    ip_result = ip.build_global_configuration(missing_columns, strategies)

    assert fp_result == ip_result
    assert set(fp_result) == {"sales", "quantity", "region"}


def test_build_column_configurations():
    column_strategies = {
        "sales": {
            "data_type": fp.NUMERICAL,
            "strategy": "median",
            "custom_value": None,
        },
        "region": {
            "data_type": fp.CATEGORICAL,
            "strategy": "unknown",
            "custom_value": None,
        },
    }

    assert fp.build_column_configurations(
        column_strategies
    ) == ip.build_column_configurations(column_strategies)


# ============================================================
# 4. CONFIGURATION VALIDATION
# ============================================================

def test_validate_configuration_accepts_valid_configuration():
    dataset = sample_dataset()
    configuration = {
        "sales": {
            "data_type": fp.NUMERICAL,
            "strategy": "mean",
        },
        "quantity": {
            "data_type": fp.NUMERICAL,
            "strategy": "median",
        },
        "region": {
            "data_type": fp.CATEGORICAL,
            "strategy": "mode",
        },
        "category": {
            "data_type": fp.CATEGORICAL,
            "strategy": "unknown",
        },
    }

    assert fp.validate_configuration(dataset, configuration) is None
    assert ip.validate_configuration(
        dataset.copy(deep=True), configuration
    ) is None


@pytest.mark.parametrize(
    "configuration",
    [
        {},
        {
            "sales": {
                "data_type": fp.NUMERICAL,
                "strategy": "mean",
            }
        },
        {
            "sales": {
                "data_type": fp.CATEGORICAL,
                "strategy": "mode",
            },
            "quantity": {
                "data_type": fp.NUMERICAL,
                "strategy": "median",
            },
            "region": {
                "data_type": fp.CATEGORICAL,
                "strategy": "mode",
            },
            "category": {
                "data_type": fp.CATEGORICAL,
                "strategy": "unknown",
            },
        },
        {
            "sales": {
                "data_type": fp.NUMERICAL,
                "strategy": "not_a_strategy",
            },
            "quantity": {
                "data_type": fp.NUMERICAL,
                "strategy": "median",
            },
            "region": {
                "data_type": fp.CATEGORICAL,
                "strategy": "mode",
            },
            "category": {
                "data_type": fp.CATEGORICAL,
                "strategy": "unknown",
            },
        },
        {
            "sales": {
                "data_type": fp.NUMERICAL,
                "strategy": "custom",
                "custom_value": None,
            },
            "quantity": {
                "data_type": fp.NUMERICAL,
                "strategy": "median",
            },
            "region": {
                "data_type": fp.CATEGORICAL,
                "strategy": "mode",
            },
            "category": {
                "data_type": fp.CATEGORICAL,
                "strategy": "unknown",
            },
        },
        {
            "sales": {
                "data_type": fp.NUMERICAL,
                "strategy": "custom",
                "custom_value": "not numeric",
            },
            "quantity": {
                "data_type": fp.NUMERICAL,
                "strategy": "median",
            },
            "region": {
                "data_type": fp.CATEGORICAL,
                "strategy": "mode",
            },
            "category": {
                "data_type": fp.CATEGORICAL,
                "strategy": "unknown",
            },
        },
    ],
)
def test_validate_configuration_rejects_invalid_configuration(configuration):
    dataset = sample_dataset()

    with pytest.raises(ValueError):
        fp.validate_configuration(dataset.copy(deep=True), configuration)

    with pytest.raises(ValueError):
        ip.validate_configuration(dataset.copy(deep=True), configuration)


# ============================================================
# 5. FILL VALUE CALCULATION
# ============================================================

@pytest.mark.parametrize(
    "series, column, strategy, custom_value",
    [
        (pd.Series([10.0, 20.0, None, 40.0]), "sales", "mean", None),
        (pd.Series([10.0, 20.0, None, 40.0]), "sales", "median", None),
        (pd.Series([10.0, 20.0, None, 20.0]), "sales", "mode", None),
        (pd.Series([10.0, 20.0, None]), "sales", "zero", None),
        (pd.Series([10.0, 20.0, None]), "sales", "custom", 99),
        (pd.Series(["A", "B", None, "B"]), "region", "mode", None),
        (pd.Series(["A", None, "B"]), "region", "unknown", None),
        (pd.Series(["A", None, "B"]), "region", "custom", "Other"),
    ],
)
def test_fill_column_strategies(series, column, strategy, custom_value):
    dataset = pd.DataFrame({column: series})

    fp_result = fp.fill_column(
        dataset.copy(deep=True), column, strategy, custom_value
    )
    ip_result = ip.fill_column(
        dataset.copy(deep=True), column, strategy, custom_value
    )

    assert_frames_equal(fp_result, ip_result)
    assert not fp_result[column].isna().any()


def test_fill_column_does_not_change_functional_input():
    dataset = pd.DataFrame({"sales": [10.0, None, 30.0]})
    original = dataset.copy(deep=True)

    fp.fill_column(dataset, "sales", "mean")

    pd.testing.assert_frame_equal(dataset, original)


def test_fill_column_changes_imperative_input():
    dataset = pd.DataFrame({"sales": [10.0, None, 30.0]})

    result = ip.fill_column(dataset, "sales", "mean")

    assert result is dataset
    assert not dataset["sales"].isna().any()


@pytest.mark.parametrize(
    "column, strategy, custom_value",
    [
        ("missing_column", "mean", None),
        ("sales", "mode", None),  # Invalid for numerical columns? mode is valid.
    ],
)
def test_fill_column_invalid_column(column, strategy, custom_value):
    if column == "sales":
        pytest.skip("Mode is a supported numerical strategy.")

    dataset = sample_dataset()

    with pytest.raises(ValueError):
        fp.fill_column(dataset.copy(deep=True), column, strategy, custom_value)

    with pytest.raises(ValueError):
        ip.fill_column(dataset.copy(deep=True), column, strategy, custom_value)


def test_fill_column_rejects_invalid_strategy():
    dataset = pd.DataFrame({"sales": [10.0, None, 30.0]})

    with pytest.raises(ValueError):
        fp.fill_column(dataset.copy(deep=True), "sales", "unknown_strategy")

    with pytest.raises(ValueError):
        ip.fill_column(dataset.copy(deep=True), "sales", "unknown_strategy")


def test_fill_column_rejects_custom_without_value():
    dataset = pd.DataFrame({"sales": [10.0, None, 30.0]})

    with pytest.raises(ValueError):
        fp.fill_column(dataset.copy(deep=True), "sales", "custom")

    with pytest.raises(ValueError):
        ip.fill_column(dataset.copy(deep=True), "sales", "custom")


def test_fill_column_rejects_mean_for_entirely_empty_column():
    dataset = pd.DataFrame({"sales": [None, None]})

    with pytest.raises(ValueError):
        fp.fill_column(dataset.copy(deep=True), "sales", "mean")

    with pytest.raises(ValueError):
        ip.fill_column(dataset.copy(deep=True), "sales", "mean")


def test_fill_column_rejects_mode_for_entirely_empty_column():
    dataset = pd.DataFrame({"region": [None, None]})

    with pytest.raises(ValueError):
        fp.fill_column(dataset.copy(deep=True), "region", "mode")

    with pytest.raises(ValueError):
        ip.fill_column(dataset.copy(deep=True), "region", "mode")


# ============================================================
# 6. BATCH COLUMN STRATEGY EXECUTION
# ============================================================

def test_apply_column_strategies_with_different_column_strategies():
    dataset = sample_dataset()

    configuration = {
        "sales": {
            "data_type": fp.NUMERICAL,
            "strategy": "mean",
        },
        "quantity": {
            "data_type": fp.NUMERICAL,
            "strategy": "zero",
        },
        "region": {
            "data_type": fp.CATEGORICAL,
            "strategy": "unknown",
        },
        "category": {
            "data_type": fp.CATEGORICAL,
            "strategy": "custom",
            "custom_value": "Other",
        },
    }

    fp_result = fp.apply_column_strategies(
        dataset.copy(deep=True), configuration
    )
    ip_result = ip.apply_column_strategies(
        dataset.copy(deep=True), configuration
    )

    assert_frames_equal(fp_result, ip_result)
    assert not fp_result.isna().any().any()


def test_apply_column_strategies_rejects_incomplete_configuration():
    dataset = sample_dataset()
    incomplete_configuration = {
        "sales": {
            "data_type": fp.NUMERICAL,
            "strategy": "mean",
        }
    }

    with pytest.raises(ValueError):
        fp.apply_column_strategies(
            dataset.copy(deep=True), incomplete_configuration
        )

    with pytest.raises(ValueError):
        ip.apply_column_strategies(
            dataset.copy(deep=True), incomplete_configuration
        )


def test_apply_column_strategies_input_mutation_difference():
    dataset = sample_dataset()
    fp_input = dataset.copy(deep=True)
    ip_input = dataset.copy(deep=True)

    original_fp_input = fp_input.copy(deep=True)

    configuration = {
        "sales": {"data_type": fp.NUMERICAL, "strategy": "mean"},
        "quantity": {"data_type": fp.NUMERICAL, "strategy": "zero"},
        "region": {"data_type": fp.CATEGORICAL, "strategy": "mode"},
        "category": {"data_type": fp.CATEGORICAL, "strategy": "unknown"},
    }

    fp_result = fp.apply_column_strategies(fp_input, configuration)
    ip_result = ip.apply_column_strategies(ip_input, configuration)

    pd.testing.assert_frame_equal(fp_input, original_fp_input)
    assert ip_result is ip_input
    assert not ip_input.isna().any().any()
    assert_frames_equal(fp_result, ip_result)


# ============================================================
# 7. GLOBAL CONFIGURATION EXECUTION
# ============================================================

def test_apply_global_configuration():
    dataset = sample_dataset()

    strategies = {
        fp.NUMERICAL: {"strategy": "mean"},
        fp.CATEGORICAL: {"strategy": "mode"},
    }

    fp_result = fp.apply_global_configuration(
        dataset.copy(deep=True), strategies
    )
    ip_result = ip.apply_global_configuration(
        dataset.copy(deep=True), strategies
    )

    assert_frames_equal(fp_result, ip_result)
    assert not fp_result.isna().any().any()


def test_apply_global_configuration_with_custom_strategies():
    dataset = sample_dataset()

    strategies = {
        fp.NUMERICAL: {
            "strategy": "custom",
            "custom_value": 5,
        },
        fp.CATEGORICAL: {
            "strategy": "custom",
            "custom_value": "Not provided",
        },
    }

    fp_result = fp.apply_global_configuration(
        dataset.copy(deep=True), strategies
    )
    ip_result = ip.apply_global_configuration(
        dataset.copy(deep=True), strategies
    )

    assert_frames_equal(fp_result, ip_result)


# ============================================================
# 8. GLOBAL ROW/COLUMN REMOVAL
# ============================================================

@pytest.mark.parametrize(
    "action",
    ["remove_rows", "remove_columns", "remove_empty_columns"],
)
def test_apply_global_action(action):
    dataset = pd.DataFrame({
        "sales": [10.0, None, 30.0],
        "region": ["Cairo", "Giza", None],
        "empty": [None, None, None],
        "complete": [1, 2, 3],
    })

    fp_result = fp.apply_global_action(
        dataset.copy(deep=True), action
    )
    ip_result = ip.apply_global_action(
        dataset.copy(deep=True), action
    )

    assert_frames_equal(fp_result, ip_result)


def test_apply_global_action_rejects_unsupported_action():
    dataset = sample_dataset()

    with pytest.raises(ValueError):
        fp.apply_global_action(dataset.copy(deep=True), "invalid_action")

    with pytest.raises(ValueError):
        ip.apply_global_action(dataset.copy(deep=True), "invalid_action")


def test_apply_global_action_input_mutation_difference():
    dataset = pd.DataFrame({
        "sales": [10.0, None, 30.0],
        "region": ["Cairo", "Giza", None],
    })

    fp_input = dataset.copy(deep=True)
    ip_input = dataset.copy(deep=True)
    original_fp_input = fp_input.copy(deep=True)

    fp_result = fp.apply_global_action(fp_input, "remove_rows")
    ip_result = ip.apply_global_action(ip_input, "remove_rows")

    pd.testing.assert_frame_equal(fp_input, original_fp_input)
    assert ip_result is ip_input
    assert_frames_equal(fp_result, ip_result)
