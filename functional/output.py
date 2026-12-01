def display_preview(dataset):

    print("\nDataset Preview (First 5 Rows):")
    print(dataset.head(5).to_string(index=False))


def display_missing_values(report):

    print("\n========== Missing Values Report ==========")

    print(f"\nTotal Missing Values: {report['total_missing']}")

    print("\nMissing Values Per Column:")

    for column, count in report["missing_per_column"].items():
        percentage = report["missing_percentage"][column]

        print(f"{column}: {count} ({percentage:.2f}%)")

    print("===========================================")