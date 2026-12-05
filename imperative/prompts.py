"""Console interaction for the imperative data-processing pipeline."""

try:
    from .missing_values import DATA_TYPES, NUMERICAL, CATEGORICAL
except ImportError:
    from missing_values import DATA_TYPES, NUMERICAL, CATEGORICAL


def get_dataset_path():
    print("\nSupported formats: CSV, JSON, SQLite")
    return input("Enter the full path to your dataset: ").strip()


def _yes_no(message):
    while True:
        answer = input(message).strip().upper()
        if answer in {"Y", "N"}:
            return answer == "Y"
        print("Invalid input. Please enter Y or N.")


def confirm_format(file_format):
    print(f"\nDetected dataset format: {file_format.upper()}")
    return _yes_no("Is this correct? (Y/N): ")


def select_sqlite_table(tables):
    if len(tables) == 1:
        print(f"\nOnly one table found: {tables[0]}")
        return tables[0]

    print("\nAvailable tables:")
    number = 1
    for table in tables:
        print(f"[{number}] {table}")
        number += 1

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
    return _yes_no("Is this the correct table? (Y/N): ")


def confirm_dataset_contents():
    return _yes_no("\nAre these contents correct? (Y/N): ")


# ============================================================
# STANDARDIZATION MENU
# ============================================================

def confirm_standardization():
    print("\n========== Data Standardization ==========")
    print("The following operations will be performed:")
    print("1. Standardize column names")
    print("2. Infer data types")
    print("3. Standardize date columns")
    print("4. Standardize numerical precision")
    print("5. Standardize text values")
    return _yes_no("\nWould you like to standardize the dataset? (Y/N): ")


# ============================================================
# MISSING DATA MENU
# ============================================================

def select_missing_strategy():
    print("\n========== Missing Data Handling ==========")
    print("1. Apply strategies globally (by data type)")
    print("2. Customize strategies by column")

    while True:
        choice = input("\nSelect an option (1-2): ").strip()
        if choice == "1":
            return "global"
        if choice == "2":
            return "per_column"
        print("Invalid choice. Please select 1 or 2.")


def select_global_action():
    print("\n========== Global Missing Data Handling ==========")
    print("1. Remove rows containing missing values")
    print("2. Remove columns containing missing values")
    print("3. Remove entirely empty columns")
    print("4. Fill missing values")

    actions = {
        "1": "remove_rows",
        "2": "remove_columns",
        "3": "remove_empty_columns",
        "4": "fill",
    }

    while True:
        choice = input("\nSelect an option (1-4): ").strip()
        if choice in actions:
            return actions[choice]
        print("Invalid choice. Please select a number between 1 and 4.")


# ============================================================
# STRATEGY SELECTION
# ============================================================

def _strategy_options(data_type):
    if data_type == NUMERICAL:
        return [
            ("1", "mean"), ("2", "median"), ("3", "mode"),
            ("4", "zero"), ("5", "custom"),
        ]
    return [
        ("1", "mode"), ("2", "unknown"), ("3", "custom"),
    ]


def _select_strategy(data_type, heading):
    labels = {
        "mean": "Mean", "median": "Median", "mode": "Mode",
        "zero": "Zero", "unknown": "Unknown", "custom": "Custom value",
    }
    options = _strategy_options(data_type)

    print(f"\n========== {heading} ({data_type}) ==========")
    for number, strategy in options:
        print(f"{number}. {labels[strategy]}")

    choices = dict(options)
    while True:
        choice = input("Select a strategy: ").strip()
        if choice in choices:
            return choices[choice]
        print("Invalid choice. Please select one of the listed options.")


def _read_custom_value(label, data_type):
    while True:
        value = input(f"Enter custom value for '{label}': ").strip()
        if not value:
            print("Value cannot be empty.")
            continue

        if data_type == NUMERICAL:
            try:
                return float(value)
            except ValueError:
                print("Please enter a valid numerical value.")
        else:
            return value


# ============================================================
# GLOBAL CONFIGURATION
# ============================================================

def configure_global_strategies(missing_columns_by_type):
    """Ask once per affected data type and return selected strategies."""
    strategies = {}

    for data_type in DATA_TYPES:
        columns = missing_columns_by_type.get(data_type, ())
        if not columns:
            continue

        strategy = _select_strategy(
            data_type, f"Global {data_type.title()} Strategy"
        )

        custom_value = None
        if strategy == "custom":
            custom_value = _read_custom_value(", ".join(columns), data_type)

        strategies[data_type] = {
            "strategy": strategy,
            "custom_value": custom_value,
        }

    return strategies


# ============================================================
# PER-COLUMN CONFIGURATION
# ============================================================

def configure_columns(missing_columns_by_type):
    """Collect every column choice before returning."""
    configuration = {}

    for data_type in DATA_TYPES:
        columns = missing_columns_by_type.get(data_type, ())

        for column in columns:
            strategy = _select_strategy(
                data_type, f"Configure Column: {column}"
            )

            custom_value = None
            if strategy == "custom":
                custom_value = _read_custom_value(column, data_type)

            configuration[column] = {
                "data_type": data_type,
                "strategy": strategy,
                "custom_value": custom_value,
            }

    return configuration


# ============================================================
# CONFIGURATION SUMMARY
# ============================================================

def display_configuration(configuration):
    print("\n========== Configuration Summary ==========")
    print(
        f"{'Column':<24} {'Type':<14} "
        f"{'Strategy':<18} Custom Value"
    )
    print("-" * 75)

    for column, settings in configuration.items():
        custom_value = settings.get("custom_value")
        if custom_value is None:
            custom_value = "-"

        print(
            f"{column:<24} "
            f"{settings.get('data_type', '-'):<14} "
            f"{settings['strategy']:<18} {custom_value}"
        )

    print("-" * 75)


def confirm_configuration():
    return _yes_no("Apply these changes to the dataset? (Y/N): ")


def select_after_rejection():
    print("\nConfiguration not applied.")
    print("1. Configure again")
    print("2. Return to missing data menu")

    while True:
        choice = input("Select an option (1-2): ").strip()
        if choice in {"1", "2"}:
            return choice
        print("Invalid choice. Please select 1 or 2.")


def confirm_save(output_path):
    print("\n========== Save Processed Dataset ==========")
    print(f"Output location: {output_path}")
    return _yes_no("Save the processed dataset? (Y/N): ")


# ============================================================
# DATA TRANSFORMATION MENU
# ============================================================

COMPARISON_SYMBOLS = [">", ">=", "<", "<=", "==", "!="]
ARITHMETIC_SYMBOLS = ["+", "-", "*", "/"]
AGGREGATIONS = ["sum", "mean", "count", "min", "max"]


def confirm_transformation():
    print("\n========== Data Transformation ==========")
    print("1. Filter rows based on conditions (e.g. sales > 1000)")
    print("2. Compute new columns (e.g. profit, sales growth)")
    print("3. Aggregate data by key (e.g. total sales per region)")
    return _yes_no("\nWould you like to transform the dataset? (Y/N): ")


def _select_from(options, message, allow_none=False):
    """Print numbered options and return the chosen one (or None)."""
    number = 1
    for option in options:
        print(f"  {number}. {option}")
        number += 1

    if allow_none:
        print("  0. None")

    while True:
        choice = input(message).strip()

        if allow_none and choice == "0":
            return None

        if choice.isdigit():
            position = int(choice)
            if 1 <= position <= len(options):
                return options[position - 1]

        print("Invalid choice. Please select one of the listed numbers.")


def _read_new_column_name(existing_columns):
    while True:
        name = input("Name of the new column: ").strip()
        if not name:
            print("Name cannot be empty.")
        elif name in existing_columns:
            print(f"Column '{name}' already exists.")
        else:
            return name


def configure_filters(dataset, parse_value):
    """
    Collect filter conditions into a list.

    `parse_value(series, raw)` converts typed text to the column's type.
    """
    conditions = []
    columns = list(dataset.columns)

    while True:
        if conditions:
            prompt = "\nAdd another filter condition? (Y/N): "
        else:
            prompt = "\nFilter rows by a condition? (Y/N): "

        if not _yes_no(prompt):
            break

        print("\nSelect the column to filter on:")
        column = _select_from(columns, "Column number: ")

        print("\nSelect the comparison operator:")
        symbol = _select_from(COMPARISON_SYMBOLS, "Operator number: ")

        while True:
            raw = input("Value to compare against: ").strip()
            try:
                value = parse_value(dataset[column], raw)
                break
            except ValueError:
                print("Invalid value for this column. Please try again.")

        conditions.append(
            {"column": column, "operator": symbol, "value": value}
        )

    return conditions


def configure_computed_columns(dataset, is_numeric):
    """
    Collect computed-column specifications into a list.

    `is_numeric(series)` decides which columns can be used in arithmetic.
    """
    specs = []
    columns = list(dataset.columns)
    numeric_columns = []

    for column in columns:
        if is_numeric(dataset[column]):
            numeric_columns.append(column)

    if not numeric_columns:
        print("\nNo numeric columns are available for computed columns.")
        return specs

    while True:
        if specs:
            prompt = "\nAdd another computed column? (Y/N): "
        else:
            prompt = "\nCompute a new column? (Y/N): "

        if not _yes_no(prompt):
            break

        print("\nColumn types:")
        print("  arithmetic: e.g. profit = sales - cost")
        print("  growth: percentage change from the previous row")
        kind = _select_from(["arithmetic", "growth"], "Select a type: ")

        name = _read_new_column_name(columns)

        if kind == "arithmetic":
            print("\nLeft operand column:")
            left = _select_from(numeric_columns, "Column number: ")

            print("\nOperator:")
            symbol = _select_from(ARITHMETIC_SYMBOLS, "Operator number: ")

            print("\nRight operand column (0 to enter a constant number):")
            right = _select_from(numeric_columns, "Column number: ", True)

            while right is None:
                try:
                    right = float(input("Constant number: ").strip())
                except ValueError:
                    print("Please enter a valid number.")

            spec = {
                "type": "arithmetic",
                "name": name,
                "left": left,
                "operator": symbol,
                "right": right,
            }
        else:
            print("\nColumn to measure growth of:")
            column = _select_from(numeric_columns, "Column number: ")

            print("\nOrder rows by (0 to keep the current order):")
            order_by = _select_from(columns, "Column number: ", True)

            print("\nCompute growth separately per group (0 for no grouping):")
            group_by = _select_from(columns, "Column number: ", True)

            spec = {
                "type": "growth",
                "name": name,
                "column": column,
                "order_by": order_by,
                "group_by": group_by,
            }

        specs.append(spec)
        columns.append(name)
        numeric_columns.append(name)

    return specs


def configure_aggregation(dataset, is_numeric):
    """Return {"group_by", "column", "function"} or None."""
    if not _yes_no("\nAggregate data by a key column? (Y/N): "):
        return None

    columns = list(dataset.columns)

    print("\nGroup by column:")
    group_by = _select_from(columns, "Column number: ")

    value_columns = []
    for column in columns:
        if column != group_by:
            value_columns.append(column)

    print("\nColumn to aggregate:")
    column = _select_from(value_columns, "Column number: ")

    if is_numeric(dataset[column]):
        functions = AGGREGATIONS
    else:
        functions = ["count"]

    print("\nAggregation function:")
    function = _select_from(functions, "Function number: ")

    return {"group_by": group_by, "column": column, "function": function}


def display_transformation_spec(spec):
    print("\n========== Transformation Summary ==========")

    if spec["filters"]:
        print("Filters:")
        for condition in spec["filters"]:
            print(
                f"  {condition['column']} {condition['operator']} "
                f"{condition['value']}"
            )
    else:
        print("Filters: none")

    if spec["computed_columns"]:
        print("Computed columns:")
        for item in spec["computed_columns"]:
            if item["type"] == "arithmetic":
                print(
                    f"  {item['name']} = {item['left']} "
                    f"{item['operator']} {item['right']}"
                )
            else:
                order_by = item["order_by"] or "current"
                group_by = item["group_by"] or "none"
                print(
                    f"  {item['name']} = growth of {item['column']} "
                    f"(order: {order_by}, group: {group_by})"
                )
    else:
        print("Computed columns: none")

    aggregation = spec["aggregation"]
    if aggregation:
        print(
            f"Aggregation: {aggregation['function']} of "
            f"{aggregation['column']} by {aggregation['group_by']}"
        )
    else:
        print("Aggregation: none")

    print("-" * 44)


def confirm_transformation_spec():
    return _yes_no("Apply this transformation? (Y/N): ")


def confirm_save_aggregation(output_path):
    print("\n========== Save Aggregated Data ==========")
    print(f"Output location: {output_path}")
    return _yes_no("Save the aggregated data? (Y/N): ")
