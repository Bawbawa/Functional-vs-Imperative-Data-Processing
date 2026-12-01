# Data Processing Pipeline: Functional vs. Imperative Programming

A data processing pipeline implemented twice: once using Functional Programming and once using Imperative Programming.

The project uses the same processing tasks in both implementations to explore how the two paradigms differ in their approach to data handling, transformations, state management, and code organization.

## Features

The pipeline guides users through the data processing workflow, allowing them to choose which operations to perform.

- **Data Loading:** Supports CSV, JSON, and SQLite databases.
- **Schema Detection:** Automatically detects columns and their data types.
- **Data Cleaning:** Handles missing values by filling them with defaults or removing affected rows.
- **Data Transformation:** Filters rows, creates calculated columns, and aggregates data using sum, mean, or count.
- **Data Analysis:** Calculates statistical summaries and performs trend and correlation analysis.
- **Visualization:** Generates charts to explore processed data.
- **Output:** Displays results and exports processed datasets and visualizations.

## Project Structure

```text
C:.
│   .gitignore
│   Create_SQLiteDB.py
│   README.md
│   requirements.txt
│   
├───config
│       settings.py
│       
├───docs
│       comparison.md
│       
├───functional
│   │   analysis.py
│   │   fp_utils.py
│   │   loaders.py
│   │   main.py
│   │   missing_values.py
│   │   output.py
│   │   pipeline.py
│   │   prompts.py
│   │   saver.py
│   │   schema.py
│   │   standardization.py
│   │   transform.py
│   │   visualization.py
│   │   
│   └───__pycache__
│           loaders.cpython-314.pyc
│           missing_values.cpython-314.pyc
│           output.cpython-314.pyc
│           prompts.cpython-314.pyc
│           saver.cpython-314.pyc
│           schema.cpython-314.pyc
│           standardization.cpython-314.pyc
│           
├───imperative
│   │   analysis.py
│   │   fp_utils.py
│   │   loaders.py
│   │   main.py
│   │   missing_values.py
│   │   output.py
│   │   pipeline.py
│   │   prompts.py
│   │   saver.py
│   │   schema.py
│   │   standardization.py
│   │   transform.py
│   │   visualization.py
│   │   
│   └───__pycache__
│           loaders.cpython-314.pyc
│           main.cpython-314.pyc
│           missing_values.cpython-314.pyc
│           output.cpython-314.pyc
│           prompts.cpython-314.pyc
│           saver.cpython-314.pyc
│           schema.cpython-314.pyc
│           standardization.cpython-314.pyc
│           
└───tests
    │   test.py
    │   test_functional-vs-imperative-standardization.py
    │   test_missing-values.py
    │   test_standardization.py
    │   
    ├───fixtures
    │       sales.csv
    │       sales.db
    │       sales.json
    │       
    └───__pycache__
            test_functional-vs-imperative-standardization.cpython-314.pyc
            test_standardization.cpython-314.pyc
```

## Implementation

Both versions provide the same functionality but approach the problem differently.

### Functional Programming

The functional implementation emphasizes:

- Pure functions for data processing and analysis.
- Immutable data rather than modifying existing state.
- Function composition and reusable transformations.
- Separation of side effects from the core processing logic.

The core pipeline receives raw data and a processing specification, then returns the results:

`(raw_rows, spec) → results`

User interaction, data loading, and file output are handled separately from the core pipeline.

### Imperative Programming

The imperative implementation uses:

- Sequential instructions to perform operations.
- Loops and conditional statements for control flow.
- Mutable data structures and explicit state management.
- Step-by-step procedures for processing data.

## Getting Started

### Requirements

- Python 3.10+
- pip

### 1. Clone the repository

```bash
git clone <repository-url>
cd data-pipeline
```

### 2. Create and activate a virtual environment

```bash
python -m venv venv
```

On Windows (PowerShell):

```powershell
.\venv\Scripts\Activate.ps1
```

On Linux/macOS:

```bash
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

## Running the Project

Run either implementation independently.

**Functional:**

```bash
python -m functional.main
```

**Imperative:**

```bash
python -m imperative.main
```

## Example Workflow

When the application starts, it guides the user through the following steps:

1. Select a data source (CSV, JSON, or SQLite) and provide its path.
2. Review the automatically detected columns and data types.
3. Choose how to handle missing values.
4. Apply optional filters.
5. Calculate new columns, such as sales growth.
6. Aggregate data by a selected column.
7. Choose statistical analysis, trend analysis, or correlation.
8. Generate charts and specify the output directory.

The pipeline then processes the data according to the selected options.

## Testing

Run the test suite using:

```bash
pytest
```

Tests cover individual modules and pipeline behavior in both implementations.

## Comparison

The project includes `docs/comparison.md`, which discusses the differences between the two implementations, including:

- State management and mutability.
- Pure and impure functions.
- Control flow and data transformations.
- Code organization and readability.
- Testing and maintainability.
