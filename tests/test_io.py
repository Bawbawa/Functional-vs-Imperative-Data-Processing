import importlib
import json
import subprocess
import sys

import pandas as pd
import pytest


@pytest.mark.parametrize("paradigm", ["functional", "imperative"])
@pytest.mark.parametrize("format,suffix", [("csv", ".csv"), ("json", ".json"), ("sqlite", ".db")])
def test_round_trip(tmp_path, paradigm, format, suffix):
    loader = importlib.import_module(f"{paradigm}.loaders")
    saver = importlib.import_module(f"{paradigm}.saver")
    source = pd.DataFrame({"sales": [1.5, 2.5], "region": ["a", "b"]})
    path = tmp_path / ("data" + suffix)
    saver.save_dataset(source, path, format, "sales")
    pd.testing.assert_frame_equal(loader.load_dataset(path, format, "sales"), source)


@pytest.mark.parametrize("paradigm", ["functional", "imperative"])
def test_cli_exports_and_charts(tmp_path, paradigm):
    out = tmp_path / paradigm
    run = subprocess.run(
        [
            sys.executable,
            "-m",
            f"{paradigm}.main",
            "tests/fixtures/sales.csv",
            "--config",
            "config/demo.json",
            "--output",
            str(out),
            "--charts",
        ],
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert run.returncode == 0, run.stderr + run.stdout
    report = json.loads((out / "report.json").read_text())
    assert report["quality"]["input_rows"] == 8
    assert report["summary"]["sales"]["count"] == 8
    assert (out / "processed.csv").is_file()
    assert (out / "aggregation.png").read_bytes().startswith(b"\x89PNG")
    assert (out / "trend.png").read_bytes().startswith(b"\x89PNG")


def test_cli_invalid_input_is_readable(tmp_path):
    run = subprocess.run(
        [sys.executable, "-m", "functional.main", str(tmp_path / "absent.csv")],
        capture_output=True,
        text=True,
    )
    assert run.returncode != 0
    assert "error:" in run.stderr.lower()
    assert "Traceback" not in run.stderr


@pytest.mark.parametrize("paradigm", ["functional", "imperative"])
def test_interactive_workflow(tmp_path, paradigm):
    source = tmp_path / "clean.csv"
    source.write_text("sales,region\n12,A\n15,B\n")
    answers = "\n".join([str(source), "Y", "Y", "Y", "N", "N", "N"]) + "\n"
    run = subprocess.run(
        [sys.executable, "-m", f"{paradigm}.main"],
        input=answers,
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert run.returncode == 0, run.stderr
    assert "Error:" not in run.stdout
    assert "Cancelled" not in run.stdout
    assert "12" in run.stdout


@pytest.mark.parametrize("paradigm", ["functional", "imperative"])
def test_missing_sqlite_does_not_create_database(tmp_path, paradigm):
    loader = importlib.import_module(f"{paradigm}.loaders")
    path = tmp_path / "missing.db"
    with pytest.raises(Exception):
        loader.load_dataset(path, "sqlite", "sales")
    assert not path.exists()
