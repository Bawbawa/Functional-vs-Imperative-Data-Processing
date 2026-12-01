"""Validate dataset paths and identify supported file formats."""

from pathlib import Path


SUPPORTED_FORMATS = {
    ".csv": "csv",
    ".json": "json",
    ".db": "sqlite",
    ".sqlite": "sqlite",
    ".sqlite3": "sqlite",
}


def validate_path(path):
    """Check that the supplied path exists and points to a file."""
    dataset_path = Path(path)

    if not dataset_path.exists():
        raise FileNotFoundError("Dataset not found.")

    if not dataset_path.is_file():
        raise ValueError("The provided path is not a file.")

    return dataset_path


def detect_format(path):
    """Return the supported dataset format based on its extension."""
    extension = Path(path).suffix.lower()

    if extension in SUPPORTED_FORMATS:
        return SUPPORTED_FORMATS[extension]

    if extension:
        raise ValueError(f"Unsupported file format: {extension}")

    raise ValueError("Unsupported file format: No extension")
