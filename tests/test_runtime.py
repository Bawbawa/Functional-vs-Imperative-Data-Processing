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


def test_cli_rolls_back_output_directory_when_write_adapter_fails(tmp_path, capsys):
    class ReadOkWriteFailsAdapter:
        def read(self):
            return pd.DataFrame({"Sales": [10.0, 20.0]})

        def write(self, dataset):
            raise StorageError("Write target unavailable")

    runtime = replace(
        create_runtime("functional"),
        repositories=lambda path, table=None: ReadOkWriteFailsAdapter(),
    )
    output_dir = tmp_path / "partial_report"
    with pytest.raises(SystemExit) as exit_info:
        main(runtime, ["source.memory", "--output", str(output_dir)])
    assert exit_info.value.code == 2
    assert "Write target unavailable" in capsys.readouterr().err
    assert not output_dir.exists()


def test_cli_reports_descriptive_error_for_malformed_pipeline_config(tmp_path, capsys):
    config_path = tmp_path / "bad_config.json"
    config_path.write_text('{"filters": [{"column": "sales"}]}', encoding="utf-8")
    source_path = tmp_path / "sales.csv"
    source_path.write_text("sales\n10\n", encoding="utf-8")
    output_dir = tmp_path / "report"
    with pytest.raises(SystemExit) as exit_info:
        main(
            create_runtime("functional"),
            [str(source_path), "--config", str(config_path), "--output", str(output_dir)],
        )
    assert exit_info.value.code == 2
    err = capsys.readouterr().err
    assert "filter condition" in err.lower()
    assert not output_dir.exists()


def test_interactive_supports_custom_multi_table_adapter_without_ui_changes(monkeypatch, capsys):
    from presentation.app import interactive

    tables_store: dict[str, pd.DataFrame] = {
        "metrics": pd.DataFrame({"Sales": [15.0, 25.0], "Region": ["North", "South"]})
    }
    saved: dict[tuple[str, str | None], pd.DataFrame] = {}

    class MemoryCatalog:
        def list_tables(self) -> list[str]:
            return ["metrics"]

    class MemoryTableRepo:
        def __init__(self, path, table):
            self.path = path
            self.table = table

        def read(self):
            return tables_store[self.table].copy(deep=True)

        def write(self, dataset):
            saved[(self.path.name, self.table)] = dataset.copy(deep=True)
            return self.path

    runtime = replace(
        create_runtime("functional"),
        repositories=lambda path, table=None: MemoryTableRepo(path, table),
        catalogs=lambda path: MemoryCatalog(),
        detect_format=lambda path: "duckdb",
        supported_formats=("duckdb",),
    )
    answers = iter(["virtual.duckdb", "Y", "Y", "Y", "Y", "N", "n", "Y"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(answers))
    interactive(runtime)
    out = capsys.readouterr().out
    assert "DUCKDB" in out
    assert ("virtual_processed.duckdb", "metrics") in saved
    assert saved[("virtual_processed.duckdb", "metrics")]["sales"].tolist() == [15.0, 25.0]


def test_unknown_processing_strategy_is_rejected():
    with pytest.raises(ValueError, match="Unknown processing style"):
        create_runtime("unknown")
