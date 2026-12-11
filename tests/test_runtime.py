"""Demonstrate that presentation works with injected adapters, without real storage."""

from dataclasses import replace

import pandas as pd
import pytest

from application.ports import StorageError
from bootstrap import create_runtime
from presentation.cli import main


@pytest.mark.parametrize("paradigm", ["functional", "imperative"])
def test_cli_accepts_memory_adapter_instead_of_file_storage(tmp_path, paradigm, capsys):
    data = pd.DataFrame({" Sales ": [10.0, 20.0]})
    writes = {}

    class MemoryAdapter:
        def __init__(self, path):
            self.path = path

        def read(self):
            return data.copy(deep=True)

        def write(self, dataset):
            writes[self.path.name] = dataset.copy(deep=True)
            return self.path

    runtime = replace(
        create_runtime(paradigm), repositories=lambda path, table=None: MemoryAdapter(path)
    )
    main(runtime, ["nonexistent.memory", "--output", str(tmp_path / "report")])
    assert writes["processed.csv"]["sales"].tolist() == [10.0, 20.0]
    assert data.columns.tolist() == [" Sales "]
    assert "Results saved" in capsys.readouterr().out


def test_cli_handles_adapter_failure_through_contract(tmp_path, capsys):
    class FailingAdapter:
        def read(self):
            raise StorageError("Storage unavailable")

    runtime = replace(
        create_runtime("functional"), repositories=lambda path, table=None: FailingAdapter()
    )
    with pytest.raises(SystemExit) as exit_info:
        main(runtime, ["source.memory", "--output", str(tmp_path / "report")])
    assert exit_info.value.code == 2
    assert "Storage unavailable" in capsys.readouterr().err
    assert not (tmp_path / "report").exists()


def test_unknown_processing_strategy_is_rejected():
    with pytest.raises(ValueError, match="Unknown processing style"):
        create_runtime("unknown")
