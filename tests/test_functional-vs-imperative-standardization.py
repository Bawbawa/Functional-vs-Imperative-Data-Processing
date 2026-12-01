import pandas as pd

from functional.standardization import standardize_dataset as fp_standardize
from imperative.standardization import standardize_dataset as ip_standardize


# Load the same dataset
df = pd.read_csv("tests/fixtures/sales.csv")

# Preserve original data
original = df.copy(deep=True)

# Run both implementations
fp_result = fp_standardize(df.copy(deep=True))
ip_result = ip_standardize(df.copy(deep=True))


# Compare results
pd.testing.assert_frame_equal(fp_result, ip_result)

print("Both implementations produce identical results!")


# Verify original dataset remains unchanged
pd.testing.assert_frame_equal(df, original)

print("Original dataset remains unchanged!")