from pathlib import Path


SUPPORTED_FORMATS = {
    ".csv": "csv",
    ".json": "json",
    ".db": "sqlite",
    ".sqlite": "sqlite",
    ".sqlite3": "sqlite"
}


def validate_path(path):
    dataset_path = Path(path)

    if not dataset_path.exists():
        raise FileNotFoundError("Dataset not found.")

    if not dataset_path.is_file():
        raise ValueError("The provided path is not a file.")

    return dataset_path


def detect_format(path):
    extension = path.suffix.lower()

    file_format = SUPPORTED_FORMATS.get(extension)

    if file_format is None:
        raise ValueError(
            f"Unsupported file format: {extension or 'No extension'}"
        )

    return file_format