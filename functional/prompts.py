"""Console interaction. Side effects are deliberately kept outside the FP core."""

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

    tuple(
        map(
            lambda pair: print(f"[{pair[0]}] {pair[1]}"),
            enumerate(tables, start=1)
        )
    )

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

    return (
        (
            ("1", "mean"),
            ("2", "median"),
            ("3", "mode"),
            ("4", "zero"),
            ("5", "custom"),
        )
        if data_type == NUMERICAL
        else (
            ("1", "mode"),
            ("2", "unknown"),
            ("3", "custom"),
        )
    )


def _select_strategy(data_type, heading):

    labels = {
        "mean": "Mean",
        "median": "Median",
        "mode": "Mode",
        "zero": "Zero",
        "unknown": "Unknown",
        "custom": "Custom value",
    }

    options = _strategy_options(data_type)

    print(f"\n========== {heading} ({data_type}) ==========")

    tuple(
        map(
            lambda option: print(
                f"{option[0]}. {labels[option[1]]}"
            ),
            options
        )
    )

    choices = dict(options)

    while True:

        choice = input("Select a strategy: ").strip()

        if choice in choices:
            return choices[choice]

        print("Invalid choice. Please select one of the listed options.")


def _read_custom_value(label, data_type):

    while True:

        value = input(
            f"Enter custom value for '{label}': "
        ).strip()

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
    """Ask once per affected data type and return the selected strategies."""

    def configure_type(data_type):

        columns = missing_columns_by_type.get(data_type, ())

        if not columns:
            return None

        strategy = _select_strategy(
            data_type,
            f"Global {data_type.title()} Strategy"
        )

        custom = (
            _read_custom_value(", ".join(columns), data_type)
            if strategy == "custom"
            else None
        )

        return data_type, {
            "strategy": strategy,
            "custom_value": custom,
        }

    return dict(
        filter(
            None,
            map(configure_type, DATA_TYPES)
        )
    )


# ============================================================
# PER-COLUMN CONFIGURATION
# ============================================================

def configure_columns(missing_columns_by_type):
    """
    Collect every column choice before returning.

    No dataset transformation occurs here.
    """

    columns = tuple(
        (data_type, column)
        for data_type in DATA_TYPES
        for column in missing_columns_by_type.get(data_type, ())
    )

    def configure_column(item):

        data_type, column = item

        strategy = _select_strategy(
            data_type,
            f"Configure Column: {column}"
        )

        custom = (
            _read_custom_value(column, data_type)
            if strategy == "custom"
            else None
        )

        return column, {
            "data_type": data_type,
            "strategy": strategy,
            "custom_value": custom,
        }

    return dict(
        map(configure_column, columns)
    )


# ============================================================
# CONFIGURATION SUMMARY
# ============================================================

def display_configuration(configuration):

    print("\n========== Configuration Summary ==========")

    print(
        f"{'Column':<24} "
        f"{'Type':<14} "
        f"{'Strategy':<18} "
        "Custom Value"
    )

    print("-" * 75)

    tuple(
        map(
            lambda item: print(
                f"{item[0]:<24} "
                f"{item[1].get('data_type', '-'):<14} "
                f"{item[1]['strategy']:<18} "
                f"{item[1].get('custom_value') if item[1].get('custom_value') is not None else '-'}"
            ),
            configuration.items()
        )
    )

    print("-" * 75)


def confirm_configuration():
    return _yes_no(
        "Apply these changes to the dataset? (Y/N): "
    )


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
    """Ask the user whether to save the processed dataset."""
    print("\n========== Save Processed Dataset ==========")
    print(f"Output location: {output_path}")
    return _yes_no("Save the processed dataset? (Y/N): ")


# ============================================================
# DATA TRANSFORMATION MENU
# ============================================================

_COMPARISON_SYMBOLS = (">", ">=", "<", "<=", "==", "!=")
_ARITHMETIC_SYMBOLS = ("+", "-", "*", "/")
_AGGREGATIONS = ("sum", "mean", "count", "min", "max")


def confirm_transformation():
    print("\n========== Data Transformation ==========")
    print("1. Filter rows based on conditions (e.g. sales > 1000)")
    print("2. Compute new columns (e.g. profit, sales growth)")
    print("3. Aggregate data by key (e.g. total sales per region)")

    return _yes_no("\nWould you like to transform the dataset? (Y/N): ")


def _select_from(options, message, allow_none=False):
    """Print numbered options and return the chosen one (or None)."""

    tuple(
        map(
            lambda pair: print(f"  {pair[0]}. {pair[1]}"),
            enumerate(options, start=1)
        )
    )

    if allow_none:
        print("  0. None")

    while True:
        choice = input(message).strip()

        if allow_none and choice == "0":
            return None

        if choice.isdigit() and 1 <= int(choice) <= len(options):
            return options[int(choice) - 1]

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


def _read_condition_value(series, parse_value):
    while True:
        raw = input("Value to compare against: ").strip()

        try:
            return parse_value(series, raw)
        except ValueError:
            print("Invalid value for this column. Please try again.")


def _read_constant():
    while True:
        try:
            return float(input("Constant number: ").strip())
        except ValueError:
            print("Please enter a valid number.")


def configure_filters(dataset, parse_value):
    """
    Collect filter conditions as an immutable tuple.

    `parse_value(series, raw)` converts typed text to the column's type.
    """

    def ask_condition():
        print("\nSelect the column to filter on:")
        column = _select_from(tuple(dataset.columns), "Column number: ")

        print("\nSelect the comparison operator:")
        symbol = _select_from(_COMPARISON_SYMBOLS, "Operator number: ")

        value = _read_condition_value(dataset[column], parse_value)

        return {"column": column, "operator": symbol, "value": value}

    def collect(conditions):
        prompt = (
            "\nAdd another filter condition? (Y/N): "
            if conditions
            else "\nFilter rows by a condition? (Y/N): "
        )

        return (
            collect((*conditions, ask_condition()))
            if _yes_no(prompt)
            else conditions
        )

    return collect(())


def configure_computed_columns(dataset, is_numeric):
    """
    Collect computed-column specifications as an immutable tuple.

    `is_numeric(series)` decides which columns can be used in arithmetic.
    """

    def ask_arithmetic(columns, numeric_columns):
        name = _read_new_column_name(columns)

        print("\nLeft operand column:")
        left = _select_from(numeric_columns, "Column number: ")

        print("\nOperator:")
        symbol = _select_from(_ARITHMETIC_SYMBOLS, "Operator number: ")

        print("\nRight operand column (0 to enter a constant number):")
        right_column = _select_from(numeric_columns, "Column number: ", True)

        return {
            "type": "arithmetic",
            "name": name,
            "left": left,
            "operator": symbol,
            "right": (
                right_column
                if right_column is not None
                else _read_constant()
            ),
        }

    def ask_growth(columns, numeric_columns):
        name = _read_new_column_name(columns)

        print("\nColumn to measure growth of:")
        column = _select_from(numeric_columns, "Column number: ")

        print("\nOrder rows by (0 to keep the current order):")
        order_by = _select_from(columns, "Column number: ", True)

        print("\nCompute growth separately per group (0 for no grouping):")
        group_by = _select_from(columns, "Column number: ", True)

        return {
            "type": "growth",
            "name": name,
            "column": column,
            "order_by": order_by,
            "group_by": group_by,
        }

    builders = {"arithmetic": ask_arithmetic, "growth": ask_growth}

    def collect(specs, columns, numeric_columns):
        prompt = (
            "\nAdd another computed column? (Y/N): "
            if specs
            else "\nCompute a new column? (Y/N): "
        )

        if not _yes_no(prompt):
            return specs

        print("\nColumn types:")
        print("  arithmetic: e.g. profit = sales - cost")
        print("  growth: percentage change from the previous row")

        kind = _select_from(tuple(builders), "Select a type: ")
        spec = builders[kind](columns, numeric_columns)

        return collect(
            (*specs, spec),
            (*columns, spec["name"]),
            (*numeric_columns, spec["name"]),
        )

    columns = tuple(dataset.columns)

    numeric_columns = tuple(
        filter(lambda column: is_numeric(dataset[column]), columns)
    )

    if not numeric_columns:
        print("\nNo numeric columns are available for computed columns.")
        return ()

    return collect((), columns, numeric_columns)


def configure_aggregation(dataset, is_numeric):
    """Return {"group_by", "column", "function"} or None."""

    if not _yes_no("\nAggregate data by a key column? (Y/N): "):
        return None

    columns = tuple(dataset.columns)

    print("\nGroup by column:")
    group_by = _select_from(columns, "Column number: ")

    print("\nColumn to aggregate:")
    column = _select_from(
        tuple(filter(lambda name: name != group_by, columns)),
        "Column number: "
    )

    functions = (
        _AGGREGATIONS
        if is_numeric(dataset[column])
        else ("count",)
    )

    print("\nAggregation function:")
    function = _select_from(functions, "Function number: ")

    return {"group_by": group_by, "column": column, "function": function}


def _describe_computed_column(spec):
    return (
        f"  {spec['name']} = {spec['left']} {spec['operator']} {spec['right']}"
        if spec["type"] == "arithmetic"
        else (
            f"  {spec['name']} = growth of {spec['column']}"
            f" (order: {spec['order_by'] or 'current'},"
            f" group: {spec['group_by'] or 'none'})"
        )
    )


def display_transformation_spec(spec):
    print("\n========== Transformation Summary ==========")

    filters = spec["filters"]
    computed = spec["computed_columns"]
    aggregation = spec["aggregation"]

    print("Filters:" if filters else "Filters: none")

    tuple(map(
        lambda item: print(
            f"  {item['column']} {item['operator']} {item['value']}"
        ),
        filters
    ))

    print("Computed columns:" if computed else "Computed columns: none")

    tuple(map(
        lambda item: print(_describe_computed_column(item)),
        computed
    ))

    print(
        f"Aggregation: {aggregation['function']} of {aggregation['column']}"
        f" by {aggregation['group_by']}"
        if aggregation
        else "Aggregation: none"
    )

    print("-" * 44)


def confirm_transformation_spec():
    return _yes_no("Apply this transformation? (Y/N): ")


def confirm_save_aggregation(output_path):
    print("\n========== Save Aggregated Data ==========")
    print(f"Output location: {output_path}")
    return _yes_no("Save the aggregated data? (Y/N): ")
