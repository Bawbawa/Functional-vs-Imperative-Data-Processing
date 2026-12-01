import pandas as pd


from functional.standardization import (
    standardize_column_names,
    infer_column_types,
    standardize_data_types,
    standardize_dates,
    standardize_numeric_precision,
    standardize_dataset
)


# Sample dataset
df = pd.DataFrame({
    " Customer Name ": ["Alice", "Bob", "Charlie"],
    "Age": [25, 30, 35],
    "Salary": [1500.567, 2000.789, 1800.123],
    "Registration Date": [
        "2025-01-15",
        "2025-02-20",
        "2025-03-10"
    ]
})

original_copy = df.copy(deep=True)

# Test column names
result = standardize_column_names(df)
print("Standardized Columns:")
print(result.columns.tolist())


# Test type inference
result = infer_column_types(df)
print("\nInferred Types:")
print(result.dtypes)


# Test date conversion
result = standardize_dates(
    standardize_column_names(df)
)
print("\nStandardized Dates:")
print(result.dtypes)


# Test numerical precision
result = standardize_numeric_precision(
    infer_column_types(
        standardize_column_names(df)
    )
)
print("\nNumerical Precision:")
print(result["salary"])


# Test complete standardization
result = standardize_dataset(df)
print("\nComplete Standardization:")
print(result)
print(result.dtypes)


# Verify original DataFrame wasn't modified
print("\nOriginal DataFrame:")
print(df.columns.tolist())

pd.testing.assert_frame_equal(df, original_copy)

print("Immutability test passed!")