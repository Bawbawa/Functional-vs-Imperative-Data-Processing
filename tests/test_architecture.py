"""Guard architectural boundaries so storage details cannot drift into the core."""

import ast
from pathlib import Path


def imported_roots(path):
    tree = ast.parse(path.read_text())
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
        for path in Path(folder).glob("*.py"):
            if path.name == "main.py":  # executable entry points are composition boundaries
                continue
            assert not imported_roots(path) & forbidden, path


def test_only_composition_root_selects_concrete_storage():
    for path in [*Path("presentation").glob("*.py"), Path("Create_SQLiteDB.py")]:
        assert not imported_roots(path) & {"infrastructure", "sqlite3"}, path


def test_sqlite_driver_and_sql_calls_are_confined_to_repository():
    files = [
        *Path("application").rglob("*.py"),
        *Path("presentation").rglob("*.py"),
        *Path("infrastructure").rglob("*.py"),
        *Path("functional").glob("*.py"),
        *Path("imperative").glob("*.py"),
        Path("Create_SQLiteDB.py"),
        Path("bootstrap.py"),
    ]
    for path in files:
        if path == Path("infrastructure/repositories/sqlite.py"):
            continue
        assert "sqlite3" not in imported_roots(path), path
        tree = ast.parse(path.read_text())
        assert not any(
            isinstance(node, ast.Attribute) and node.attr in {"read_sql_query", "to_sql"}
            for node in ast.walk(tree)
        ), path


def test_presentation_does_not_resolve_its_own_dependencies():
    for path in Path("presentation").glob("*.py"):
        assert not imported_roots(path) & {"bootstrap", "importlib"}, path


def test_runtime_contracts_do_not_use_untyped_modules():
    for path in [Path("bootstrap.py"), *Path("application").glob("*.py")]:
        assert "ModuleType" not in path.read_text(), path
