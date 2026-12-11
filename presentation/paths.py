"""Output naming policy for the interactive application."""

from pathlib import Path


def build_output_path(source: Path, label: str = "processed") -> Path:
    output = source.with_name(f"{source.stem}_{label}{source.suffix}")
    counter = 2
    while output.exists():
        output = source.with_name(f"{source.stem}_{label}_{counter}{source.suffix}")
        counter += 1
    return output
