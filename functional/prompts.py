import pandas as pd


def get_dataset_path():
    print("\nSupported formats: CSV, JSON, SQLite")
    return input("Enter the full path to your dataset: ").strip()


def confirm_format(file_format):
    print(f"\nDetected dataset format: {file_format.upper()}")

    while True:
        answer = input("Is this correct? (Y/N): ").strip().upper()

        if answer in ("Y", "N"):
            return answer == "Y"

        print("Invalid input. Please enter Y or N.")


def select_sqlite_table(tables):

    # Automatically select if only one table exists
    if len(tables) == 1:
        print(f"\nOnly one table found: {tables[0]}")
        return tables[0]

    print("\nAvailable tables:")

    for index, table in enumerate(tables, start=1):
        print(f"[{index}] {table}")

    while True:
        try:
            choice = int(input("\nSelect a table by number: "))

            if 1 <= choice <= len(tables):
                return tables[choice - 1]

            print("Invalid selection. Choose a number from the list.")

        except ValueError:
            print("Invalid input. Please enter a number.")


def confirm_table(table):

    print(f"\nSelected table: {table}")

    while True:
        answer = input("Is this the correct table? (Y/N): ").strip().upper()

        if answer == "Y":
            return True

        if answer == "N":
            return False

        print("Invalid input. Please enter Y or N.")


def confirm_dataset_contents():

    while True:
        answer = input("\nAre these contents correct? (Y/N): ").strip().upper()

        if answer == "Y":
            return True

        elif answer == "N":
            return False

        print("Invalid input. Please enter Y or N.")


def select_missing_strategy():

    print("\n========== Missing Data Handling ==========")
    print("1. Apply one strategy to the entire dataset")
    print("2. Customize strategy for each column")

    while True:

        choice = input("\nSelect an option (1-2): ").strip()

        if choice == "1":
            return "global"

        elif choice == "2":
            return "per_column"

        else:
            print("Invalid choice. Please select 1 or 2.")


def select_global_strategy():

    print("\n========== Global Missing Data Strategy ==========")

    print("\nRemoval Options:")
    print("1. Remove rows containing missing values")
    print("2. Remove columns containing missing values")
    print("3. Remove entirely empty columns")

    print("\nNumerical Filling Options:")
    print("4. Fill numerical columns with mean")
    print("5. Fill numerical columns with median")
    print("6. Fill numerical columns with mode")
    print("7. Fill numerical columns with zero")

    print("\nCategorical Filling Options:")
    print("8. Fill categorical columns with mode")
    print("9. Fill categorical columns with 'Unknown'")

    print("\nOther:")
    print("10. Fill all missing values with a custom value")

    while True:

        choice = input("\nSelect a strategy (1-10): ").strip()

        strategies = {
            "1": "remove_rows",
            "2": "remove_columns",
            "3": "remove_empty_columns",
            "4": "mean",
            "5": "median",
            "6": "mode",
            "7": "zero",
            "8": "categorical_mode",
            "9": "unknown",
            "10": "custom"
        }

        if choice in strategies:
            return strategies[choice]

        print("Invalid choice. Please select a number between 1 and 10.")


def select_column_strategy(column, data_type):

    print(f"\n========== Configure Column: {column} ==========")

    if data_type == "numerical":

        print("1. Mean")
        print("2. Median")
        print("3. Mode")
        print("4. Zero")
        print("5. Custom value")
        
        strategies = {
            "1": "mean",
            "2": "median",
            "3": "mode",
            "4": "zero",
            "5": "custom"
        }

    else:

        print("1. Mode")
        print("2. Unknown")
        print("3. Custom value")

        strategies = {
            "1": "mode",
            "2": "unknown",
            "3": "custom"
        }

    while True:

        choice = input("\nSelect a strategy: ").strip()

        if choice in strategies:
            return strategies[choice]

        print("Invalid choice. Please try again.")


def configure_columns(dataset):

    column_strategies = {}

    for column in dataset.columns:

        if not dataset[column].isna().any():
            continue

        if pd.api.types.is_numeric_dtype(dataset[column]):
            data_type = "numerical"
        else:
            data_type = "categorical"

        strategy = select_column_strategy(column, data_type)

        custom_value = None

        if strategy == "custom":

            while True:
                custom_value = input(
                    f"Enter custom value for '{column}': "
                ).strip()

                if not custom_value:
                    print("Value cannot be empty.")
                    continue

                if data_type == "numerical":
                    try:
                        custom_value = float(custom_value)
                        break
                    except ValueError:
                        print("Please enter a valid numerical value.")
                else:
                    break

        column_strategies[column] = {
            "strategy": strategy,
            "data_type": data_type,
            "custom_value": custom_value
        }

    return column_strategies


def get_custom_value():

    while True:
        value = input("\nEnter the custom value: ").strip()

        if value:
            return value

        print("Value cannot be empty.")