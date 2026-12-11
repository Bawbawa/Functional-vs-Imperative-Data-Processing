"""Guard architectural boundaries so storage details cannot drift into the core."""

import ast
from pathlib import Path

from application.ports import (
    ChartWriter,
    DatasetRepository,
    ProcessingPipeline,
    TableCatalog,
)
from application.processing import Analysis, MissingValues, Transformations
from bootstrap import create_processing_style, create_repository, create_table_catalog
from presentation.charts import save_chart


def imported_roots(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return {
        name.split(".")[0]
        for node in ast.walk(tree)
        for name in (
            [alias.name for alias in node.names]
            if isinstance(node, ast.Import)
            else [node.module or ""]
            if isinstance(node, ast.ImportFrom) and not node.level
            else []
        )
    }


def test_processing_and_application_are_independent_of_storage_and_ui():
    forbidden = {"infrastructure", "presentation", "bootstrap", "sqlite3"}
    for folder in ("functional", "imperative", "application", "common"):
        for path in Path(folder).rglob("*.py"):
            if path.name == "main.py":  # executable entry points are composition boundaries
                continue
            assert not imported_roots(path) & forbidden, path


def test_only_composition_root_selects_concrete_storage():
    guarded = [
        *Path("presentation").rglob("*.py"),
        *Path("scripts").rglob("*.py"),
        Path("Create_SQLiteDB.py"),
    ]
    for path in guarded:
        assert not imported_roots(path) & {"infrastructure", "sqlite3"}, path


def test_sqlite_driver_and_sql_calls_are_confined_to_repository():
    files = [
        *Path("application").rglob("*.py"),
        *Path("presentation").rglob("*.py"),
        *Path("infrastructure").rglob("*.py"),
        *Path("functional").rglob("*.py"),
        *Path("imperative").rglob("*.py"),
        *Path("scripts").rglob("*.py"),
        Path("Create_SQLiteDB.py"),
        Path("bootstrap.py"),
    ]
    for path in files:
        if path == Path("infrastructure/repositories/sqlite.py"):
            continue
        assert "sqlite3" not in imported_roots(path), path
        tree = ast.parse(path.read_text(encoding="utf-8"))
        assert not any(
            isinstance(node, ast.Attribute) and node.attr in {"read_sql_query", "to_sql"}
            for node in ast.walk(tree)
        ), path


def test_presentation_does_not_resolve_its_own_dependencies():
    for path in Path("presentation").rglob("*.py"):
        assert not imported_roots(path) & {"bootstrap", "importlib"}, path


def test_presentation_has_no_hardcoded_sqlite_branches():
    for path in Path("presentation").rglob("*.py"):
        if path.name == "prompts.py":
            # Default parameter fallback tuple is allowed; code must not branch on format name.
            tree = ast.parse(path.read_text(encoding="utf-8"))
            comparisons = [
                node
                for node in ast.walk(tree)
                if isinstance(node, ast.Compare) and "sqlite" in ast.unparse(node).lower()
            ]
            assert not comparisons, path
        else:
            assert "sqlite" not in path.read_text(encoding="utf-8").lower(), path


def test_runtime_contracts_do_not_use_untyped_modules():
    for path in [Path("bootstrap.py"), *Path("application").rglob("*.py")]:
        assert "ModuleType" not in path.read_text(encoding="utf-8"), path


def test_concrete_adapters_and_strategies_satisfy_protocols(tmp_path):
    for name in ("data.csv", "data.json", "data.db"):
        repo = create_repository(tmp_path / name, table="sales")
        assert isinstance(repo, DatasetRepository)
    assert isinstance(create_table_catalog(tmp_path / "data.db"), TableCatalog)
    assert isinstance(save_chart, ChartWriter)
    for paradigm in ("functional", "imperative"):
        style = create_processing_style(paradigm)
        assert isinstance(style.pipeline, ProcessingPipeline)
        assert isinstance(style.missing, MissingValues)
        assert isinstance(style.transform, Transformations)
        assert isinstance(style.analysis, Analysis)
