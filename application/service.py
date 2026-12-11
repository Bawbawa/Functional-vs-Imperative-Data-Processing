"""Load and process a dataset using caller-supplied dependencies."""

from typing import Any, Mapping

from .ports import DatasetReader, ProcessingPipeline


def process_dataset(
    reader: DatasetReader, pipeline: ProcessingPipeline, spec: Mapping[str, Any]
) -> dict:
    return pipeline(reader.read(), spec)
