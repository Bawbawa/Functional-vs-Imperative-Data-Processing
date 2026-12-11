import pandas as pd
import pytest

from application.service import list_tables, load_dataset, process_dataset, save_dataset
from functional.pipeline import run_pipeline as functional
from imperative.pipeline import run_pipeline as imperative


class MemoryReader:
    def __init__(self, data):
        self.data = data
        self.reads = 0

    def read(self):
        self.reads += 1
        return self.data.copy(deep=True)


@pytest.mark.parametrize("pipeline", [functional, imperative])
def test_service_accepts_reader_without_file_or_database(pipeline):
    reader = MemoryReader(pd.DataFrame({"Sales": [1.0, 2.0, 3.0]}))
    result = process_dataset(reader, pipeline, {"analysis": {"columns": ["sales"]}})
    assert result["summary"]["sales"]["mean"] == 2.0
    assert reader.data.columns.tolist() == ["Sales"]


def test_service_validates_spec_before_reading_storage():
    reader = MemoryReader(pd.DataFrame({"Sales": [1.0]}))
    with pytest.raises(ValueError, match="aggregation"):
        process_dataset(reader, functional, {"aggregation": {"group_by": "sales"}})
    assert reader.reads == 0


def test_service_load_list_and_save_contracts(tmp_path):
    class EmptyCatalog:
        def list_tables(self):
            return []

    class RecordingWriter:
        def __init__(self):
            self.written = None

        def write(self, dataset):
            self.written = dataset.copy(deep=True)
            return tmp_path / "saved.mem"

    with pytest.raises(ValueError, match="no tables"):
        list_tables(EmptyCatalog())
    with pytest.raises(ValueError, match="no rows"):
        load_dataset(MemoryReader(pd.DataFrame()))
    writer = RecordingWriter()
    frame = pd.DataFrame({"x": [1, 2]})
    assert save_dataset(writer, frame) == tmp_path / "saved.mem"
    pd.testing.assert_frame_equal(writer.written, frame)
