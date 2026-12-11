import json
import subprocess
import sys

import pytest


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
@pytest.mark.parametrize("suffix", [".csv", ".json", ".db"])
def test_cli_uses_repository_for_each_source(tmp_path, paradigm, suffix):
    import pandas as pd

    from bootstrap import create_repository

    source = tmp_path / ("source" + suffix)
    create_repository(source, "sales").write(pd.DataFrame({" Sales ": [10, 20]}))
    output = tmp_path / "results"
    run = subprocess.run(
        [
            sys.executable,
            "-m",
            f"{paradigm}.main",
            str(source),
            "--table",
            "sales",
            "--output",
            str(output),
        ],
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert run.returncode == 0, run.stderr
    assert pd.read_csv(output / "processed.csv")["sales"].tolist() == [10, 20]


def test_cli_reports_repository_error_without_database_traceback(tmp_path):
    run = subprocess.run(
        [sys.executable, "-m", "functional.main", str(tmp_path / "absent.db"), "--table", "sales"],
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert run.returncode != 0
    assert "Cannot read table" in run.stderr
    assert "Traceback" not in run.stderr
    assert not (tmp_path / "absent.db").exists()


def test_demo_database_creation_uses_repository_and_refuses_overwrite(tmp_path):
    from bootstrap import create_repository

    path = tmp_path / "demo.db"
    command = [sys.executable, "Create_SQLiteDB.py", str(path)]
    run = subprocess.run(command, capture_output=True, text=True, timeout=10)
    assert run.returncode == 0, run.stderr
    assert len(create_repository(path, "sales").read()) == 8
    original = path.read_bytes()
    run = subprocess.run(command, capture_output=True, text=True, timeout=10)
    assert run.returncode != 0
    assert path.read_bytes() == original
