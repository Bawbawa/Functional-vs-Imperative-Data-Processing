import pandas as pd
import pytest

from application.service import process_dataset
from functional.pipeline import run_pipeline as functional
from imperative.pipeline import run_pipeline as imperative


class MemoryReader:
    def __init__(self, data):
        self.data = data

    def read(self):
        return self.data.copy(deep=True)


@pytest.mark.parametrize("pipeline", [functional, imperative])
def test_service_accepts_reader_without_file_or_database(pipeline):
    reader = MemoryReader(pd.DataFrame({"Sales": [1.0, 2.0, 3.0]}))
    result = process_dataset(reader, pipeline, {"analysis": {"columns": ["sales"]}})
    assert result["summary"]["sales"]["mean"] == 2.0
    assert reader.data.columns.tolist() == ["Sales"]
