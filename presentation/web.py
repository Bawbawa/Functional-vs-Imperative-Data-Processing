"""Local browser interface over the same service, repositories, and processing cores.

The server only translates HTTP requests into the existing use cases. It never
processes data itself: every run goes through ``application.service.process_dataset``
with the functional and/or imperative pipeline injected by the composition root.
"""

import gc
import json
import math
import os
import shutil
import socket
import sys
import tempfile
import threading
import time
import traceback
import uuid
import webbrowser
from collections.abc import Mapping
from dataclasses import dataclass, field
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from time import perf_counter
from typing import Any
from urllib.parse import parse_qs, urlparse

import numpy as np
import pandas as pd

from application.comparison import compare_results
from application.ports import StorageError
from application.profiling import (
    SHARED_NOTES,
    STAGE_LABELS,
    measure_scaling,
    measurement_lock,
    profile_style,
)
from application.runtime import ApplicationRuntime
from application.service import (
    list_tables,
    load_dataset,
    process_dataset,
    type_filter_values,
)
from common.validation import validate_pipeline_spec

PAGE = Path(__file__).with_name("web_static") / "index.html"
MAX_UPLOAD_BYTES = 50 * 1024 * 1024
PREVIEW_ROWS = 10
DATA_ROW_LIMIT = 5000
_LOCAL_HOSTS = {"127.0.0.1", "localhost", "[::1]"}  # Host header form
_LOCAL_ORIGIN_HOSTS = {"127.0.0.1", "localhost", "::1"}  # urlparse(...).hostname form


class RequestError(ValueError):
    """A malformed request; reported to the browser with its HTTP status."""

    def __init__(self, message: str, status: HTTPStatus = HTTPStatus.BAD_REQUEST):
        super().__init__(message)
        self.status = status


# JSON conversion: pandas cells -> strict JSON (no NaN/Infinity, ISO dates)


def to_json_value(value: Any) -> Any:
    if isinstance(value, Mapping):
        return {str(key): to_json_value(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [to_json_value(item) for item in value]
    if value is None or value is pd.NA or value is pd.NaT:
        return None
    if isinstance(value, np.datetime64):
        value = pd.Timestamp(value)
    elif isinstance(value, np.generic):
        value = value.item()
    if isinstance(value, pd.Timestamp):
        if pd.isna(value):
            return None
        return value.date().isoformat() if value == value.normalize() else value.isoformat()
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, (str, int, bool)):
        return value
    return str(value)


def frame_payload(frame: pd.DataFrame | None, limit: int | None = None) -> dict | None:
    if frame is None:
        return None
    shown = frame if limit is None else frame.head(limit)
    return {
        "columns": [str(column) for column in frame.columns],
        "rows": [
            [to_json_value(cell) for cell in row]
            for row in shown.itertuples(index=False, name=None)
        ],
        "total_rows": len(frame),
    }


class _FrameReader:
    """Serve an already-loaded dataset through the DatasetReader port."""

    def __init__(self, dataset: pd.DataFrame):
        self._dataset = dataset

    def read(self) -> pd.DataFrame:
        return self._dataset.copy(deep=True)


class DatasetStore:
    """Uploaded files live in one private temporary folder, removed on shutdown."""

    def __init__(self) -> None:
        self.root = Path(tempfile.mkdtemp(prefix="fvi-web-"))
        self._paths: dict[str, Path] = {}
        self._lock = threading.Lock()

    def add(self, suffix: str, content: bytes) -> str:
        dataset_id = uuid.uuid4().hex
        path = self.root / f"{dataset_id}{suffix}"
        path.write_bytes(content)
        with self._lock:
            self._paths[dataset_id] = path
        return dataset_id

    def path(self, dataset_id: Any) -> Path:
        with self._lock:
            path = self._paths.get(dataset_id) if isinstance(dataset_id, str) else None
        if path is None:
            raise RequestError("Unknown dataset. Load a file again.", HTTPStatus.NOT_FOUND)
        return path

    def close(self) -> None:
        """Delete the upload folder; say so if Windows still holds a file open."""
        for attempt in range(3):
            try:
                shutil.rmtree(self.root)
                return
            except FileNotFoundError:
                return
            except OSError:
                gc.collect()  # release file handles of unreferenced readers
                time.sleep(0.2 * (attempt + 1))
        print(
            f"Could not delete the upload folder {self.root}; delete it by hand.", file=sys.stderr
        )


@dataclass
class WebApplication:
    """Request handlers as plain methods, so they are testable without HTTP."""

    runtimes: Mapping[str, ApplicationRuntime]
    samples: Mapping[str, Path] = field(default_factory=dict)
    demo_spec: Mapping[str, Any] | None = None
    store: DatasetStore = field(default_factory=DatasetStore)
    # The latest standardized table, reused by preview, run, profile and scaling:
    # standardizing (date parsing) is the slowest step and uploads never change.
    _standardized: dict[tuple[str, str | None], pd.DataFrame] = field(
        default_factory=dict, repr=False
    )
    _cache_lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    def __post_init__(self) -> None:
        if not self.runtimes:
            raise ValueError("The web application needs at least one processing runtime.")

    def _standardize(self, payload: Mapping[str, Any], style, dataset: pd.DataFrame):
        key = (payload.get("dataset_id"), payload.get("table") or None)
        with self._cache_lock:
            cached = self._standardized.get(key)
        if cached is not None:
            return cached
        frame = style.standardize(dataset)
        with self._cache_lock:
            self._standardized.clear()  # keep one table, bounding memory
            self._standardized[key] = frame
        return frame

    def _typed_spec(self, payload, spec, dataset: pd.DataFrame, style) -> dict[str, Any]:
        needs_frame = spec.get("filters") and spec.get("standardize", True)
        standardized = self._standardize(payload, style, dataset) if needs_frame else None
        return _client_errors(type_filter_values, spec, dataset, style, standardized)

    @property
    def _storage(self) -> ApplicationRuntime:
        # Storage adapters are identical for every paradigm; any runtime will do.
        return next(iter(self.runtimes.values()))

    def _runtime(self, paradigm: Any) -> ApplicationRuntime:
        if not isinstance(paradigm, str) or paradigm not in self.runtimes:
            raise RequestError(f"Unknown processing style: {paradigm}")
        return self.runtimes[paradigm]

    def info(self) -> dict:
        return {
            "paradigms": list(self.runtimes),
            "formats": list(self._storage.supported_formats),
            "samples": list(self.samples),
            "demo_spec": self.demo_spec,
            "max_upload_bytes": MAX_UPLOAD_BYTES,
        }

    def add_upload(self, filename: str, content: bytes) -> dict:
        if not filename:
            raise RequestError("The upload needs a file name.")
        if not content:
            raise RequestError("The uploaded file is empty.")
        suffix = Path(filename).suffix.lower()
        self._storage.detect_format(Path(filename))  # rejects unsupported extensions
        return self._describe_source(self.store.add(suffix, content), Path(filename).name)

    def add_sample(self, payload: Mapping[str, Any]) -> dict:
        name = payload.get("name")
        if not isinstance(name, str) or name not in self.samples:
            raise RequestError(f"Unknown sample dataset: {name}", HTTPStatus.NOT_FOUND)
        path = self.samples[name]
        return self._describe_source(self.store.add(path.suffix.lower(), path.read_bytes()), name)

    def _describe_source(self, dataset_id: str, name: str) -> dict:
        path = self.store.path(dataset_id)
        catalog = self._storage.catalogs(path)
        return {
            "dataset_id": dataset_id,
            "name": name,
            "format": self._storage.detect_format(path),
            "tables": list_tables(catalog) if catalog is not None else None,
        }

    def _load(self, payload: Mapping[str, Any]) -> pd.DataFrame:
        path = self.store.path(payload.get("dataset_id"))
        table = payload.get("table") or None
        if table is not None and not isinstance(table, str):
            raise RequestError("'table' must be a table name.")
        return load_dataset(self._storage.repositories(path, table))

    def preview(self, payload: Mapping[str, Any]) -> dict:
        """Describe the dataset as the pipeline will see it after (optional) standardization."""
        style = self._runtime(payload.get("paradigm", next(iter(self.runtimes)))).processing
        dataset = self._load(payload)
        if payload.get("standardize", True):
            frame = _client_errors(self._standardize, payload, style, dataset)
        else:
            frame = dataset
        report = style.missing.analyze_missing_values(frame)
        by_type = style.missing.get_missing_columns_by_type(frame)
        missing_type = {
            column: data_type for data_type, columns in by_type.items() for column in columns
        }
        return {
            "rows": len(frame),
            "columns": [
                {
                    "name": str(column),
                    "kind": _column_kind(frame[column], style.transform.is_numeric_column),
                    "missing": int(report["missing_per_column"][column]),
                    "missing_type": missing_type.get(column),
                    "distinct": int(frame[column].nunique()),
                    "span_days": _span_days(frame[column]),
                }
                for column in frame.columns
            ],
            "head": frame_payload(frame, PREVIEW_ROWS),
        }

    def run(self, payload: Mapping[str, Any]) -> dict:
        """Run one or both pipelines on the same input and report timings and agreement."""
        requested = payload.get("paradigm", "both")
        names = list(self.runtimes) if requested == "both" else [self._runtime(requested).name]
        spec = payload.get("spec", {})
        validate_pipeline_spec(spec)
        dataset = self._load(payload)
        first = self.runtimes[names[0]].processing
        runs, results = [], {}
        # Typed once, outside the timed runs, so timing covers only the pipelines.
        typed = self._typed_spec(payload, spec, dataset, first)
        with measurement_lock():  # never timed while a profile or scaling test runs
            for name in names:
                pipeline = self.runtimes[name].processing.pipeline
                start = perf_counter()
                results[name] = _client_errors(
                    process_dataset, _FrameReader(dataset), pipeline, typed
                )
                runs.append({"paradigm": name, "elapsed_ms": (perf_counter() - start) * 1000})
        result = results[names[0]]
        differences = (
            compare_results(results[names[0]], results[names[1]]) if len(names) == 2 else []
        )
        return {
            "runs": runs,
            "compared": len(names) == 2,
            "differences": differences,
            "spec": typed,
            "result": {
                "data": frame_payload(result["data"], DATA_ROW_LIMIT),
                "aggregation": frame_payload(result["aggregation"]),
                "trend": frame_payload(result["trend"]),
                "summary": result["summary"],
                "correlation": result["correlation"],
                "quality": result["quality"],
            },
        }

    def _prepared(self, payload: Mapping[str, Any]) -> tuple[pd.DataFrame, dict[str, Any]]:
        spec = payload.get("spec", {})
        validate_pipeline_spec(spec)
        dataset = self._load(payload)
        first = next(iter(self.runtimes.values())).processing
        return dataset, self._typed_spec(payload, spec, dataset, first)

    def profile(self, payload: Mapping[str, Any]) -> dict:
        """Stage-by-stage time and memory for every paradigm, with each one's Big-O table."""
        dataset, spec = self._prepared(payload)
        paradigms, result = {}, None
        for name, runtime in self.runtimes.items():
            measured = _client_errors(profile_style, runtime.processing, dataset, spec)
            result = measured.pop("result")
            paradigms[name] = measured
        missing_key = "missing_remove" if isinstance(spec.get("missing"), str) else "missing"
        complexity = {
            name: {
                stage: runtime.processing.complexity.get(
                    missing_key if stage == "missing" else stage
                )
                for stage in STAGE_LABELS
            }
            for name, runtime in self.runtimes.items()
        }
        return {
            "symbols": _symbols(dataset, spec, result),
            "dataset_bytes": int(dataset.memory_usage(deep=True).sum()),
            "paradigms": paradigms,
            "complexity": complexity,
            "shared_notes": SHARED_NOTES,
        }

    def scaling(self, payload: Mapping[str, Any]) -> dict:
        """Whole-pipeline time and memory on 1x, 2x, 4x ... copies of the dataset."""
        dataset, spec = self._prepared(payload)
        styles = {name: runtime.processing for name, runtime in self.runtimes.items()}
        measured = _client_errors(measure_scaling, styles, dataset, spec)
        return {**measured, "base_rows": len(dataset)}


def _client_errors(function, *args):
    """pandas raises TypeError when settings do not fit the data (e.g. text + number, or
    a list where a column name belongs); in a request that is the client's input."""
    try:
        return function(*args)
    except TypeError as error:
        raise ValueError(f"These pipeline settings do not fit the data: {error}") from error


def _symbols(dataset: pd.DataFrame, spec: Mapping[str, Any], result) -> dict[str, int]:
    computed = len(spec.get("computed_columns", ()))
    analysis = spec.get("analysis", {})
    missing = spec.get("missing")
    return {
        "n": len(dataset),
        "m": len(result["data"].columns) - computed,
        "k": len(spec.get("filters", ())),
        "f": len(missing) if isinstance(missing, Mapping) else 0,
        "c": computed,
        "g": len(result["aggregation"]) if result["aggregation"] is not None else 0,
        "s": len(analysis.get("columns", ())),
        "p": len(result["trend"]) if result["trend"] is not None else 0,
    }


def _span_days(series: pd.Series) -> int | None:
    """Days between the earliest and latest date, used to pick a trend period."""
    if not pd.api.types.is_datetime64_any_dtype(series.dtype) or series.notna().sum() == 0:
        return None
    return int((series.max() - series.min()).days)


def _column_kind(series: pd.Series, is_numeric) -> str:
    if pd.api.types.is_datetime64_any_dtype(series.dtype):
        return "date"
    if pd.api.types.is_bool_dtype(series.dtype):
        return "boolean"
    if is_numeric(series):
        return "number"
    return "text"


def make_handler(app: WebApplication, allow_any_host: bool = False) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        server_version = "DataPipelineWeb/1.0"

        def log_message(self, format: str, *args: Any) -> None:  # keep the console quiet
            return

        def _send(self, status: int, body: bytes, content_type: str) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            try:
                self.wfile.write(body)
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                pass  # the browser went away; nothing left to tell it

        def _json(self, payload: Any, status: int = HTTPStatus.OK) -> None:
            body = json.dumps(to_json_value(payload), allow_nan=False).encode("utf-8")
            self._send(status, body, "application/json; charset=utf-8")

        def _is_local_host(self) -> bool:
            if allow_any_host:
                return True
            host = (self.headers.get("Host") or "").rsplit(":", 1)[0]
            return host in _LOCAL_HOSTS

        def _is_same_origin(self) -> bool:
            # Browsers send Origin on cross-site POSTs; refuse other sites' pages.
            origin = self.headers.get("Origin")
            if origin is None or allow_any_host:
                return True
            return (urlparse(origin).hostname or "") in _LOCAL_ORIGIN_HOSTS

        def _body(self) -> bytes:
            try:
                length = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                raise RequestError("Content-Length must be a number.") from None
            if length < 0:
                raise RequestError("Content-Length must not be negative.")
            if length > MAX_UPLOAD_BYTES:
                raise RequestError(
                    "The file is larger than 50 MB.", HTTPStatus.REQUEST_ENTITY_TOO_LARGE
                )
            return self.rfile.read(length) if length else b""

        @staticmethod
        def _json_body(body: bytes) -> Mapping[str, Any]:
            try:
                payload = json.loads(body or b"{}")
            except json.JSONDecodeError as error:
                raise RequestError(f"Request body is not valid JSON: {error}") from None
            if not isinstance(payload, Mapping):
                raise RequestError("Request body must be a JSON object.")
            return payload

        def do_GET(self) -> None:
            if not self._is_local_host():
                return self._json({"error": "Forbidden host."}, HTTPStatus.FORBIDDEN)
            path = urlparse(self.path).path
            if path in ("/", "/index.html"):
                return self._send(HTTPStatus.OK, PAGE.read_bytes(), "text/html; charset=utf-8")
            if path == "/api/info":
                return self._json(app.info())
            return self._json({"error": "Not found."}, HTTPStatus.NOT_FOUND)

        def do_POST(self) -> None:
            # Read the whole body before answering, even to refuse: on Windows, closing a
            # socket with unread data resets the connection and the client never sees the
            # error response.
            try:
                body = self._body()
            except RequestError as error:
                self.close_connection = True
                return self._json({"error": str(error)}, error.status)
            if not self._is_local_host():
                return self._json({"error": "Forbidden host."}, HTTPStatus.FORBIDDEN)
            if not self._is_same_origin():
                return self._json({"error": "Forbidden origin."}, HTTPStatus.FORBIDDEN)
            url = urlparse(self.path)
            routes = {
                "/api/sample": lambda: app.add_sample(self._json_body(body)),
                "/api/preview": lambda: app.preview(self._json_body(body)),
                "/api/run": lambda: app.run(self._json_body(body)),
                "/api/profile": lambda: app.profile(self._json_body(body)),
                "/api/scaling": lambda: app.scaling(self._json_body(body)),
                "/api/upload": lambda: app.add_upload(
                    parse_qs(url.query).get("name", [""])[0], body
                ),
            }
            try:
                if url.path not in routes:
                    raise RequestError("Not found.", HTTPStatus.NOT_FOUND)
                return self._json(routes[url.path]())
            except RequestError as error:
                return self._json({"error": str(error)}, error.status)
            except (OSError, ValueError, StorageError) as error:
                return self._json({"error": str(error)}, HTTPStatus.BAD_REQUEST)
            except Exception as error:  # report, never hide, unexpected failures
                traceback.print_exc()
                message = f"Internal error ({type(error).__name__}): {error}"
                return self._json({"error": message}, HTTPStatus.INTERNAL_SERVER_ERROR)

    return Handler


class _Server(ThreadingHTTPServer):
    # On Windows SO_REUSEADDR lets a second process bind a port that is already in
    # use, so a second copy of the app would start silently; fail instead.
    allow_reuse_address = os.name != "nt"
    daemon_threads = True


def create_server(
    app: WebApplication,
    host: str = "127.0.0.1",
    port: int = 8000,
    allow_any_host: bool = False,
) -> _Server:
    """Local-only by default; allow_any_host serves other devices on the network."""
    return _Server((host, port), make_handler(app, allow_any_host))


def _lan_address() -> str | None:
    """This machine's address on the local network (no packets are sent)."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
            probe.connect(("192.0.2.1", 80))
            return probe.getsockname()[0]
    except OSError:
        return None


def serve(
    app: WebApplication,
    host: str = "127.0.0.1",
    port: int = 8000,
    open_browser=True,
    allow_any_host: bool = False,
):
    try:
        server = create_server(app, host, port, allow_any_host)
    except OSError as error:
        app.store.close()
        raise SystemExit(
            f"Cannot listen on {host}:{port} ({error.strerror or error}). "
            "Is the app already running? Choose another port with --port 8080."
        ) from None
    all_interfaces = host in ("0.0.0.0", "::", "")
    url = f"http://{'127.0.0.1' if all_interfaces else host}:{server.server_port}/"
    print(f"Data pipeline web app running at {url}")
    lan = _lan_address() if all_interfaces else None
    if lan:
        print(f"On your network: http://{lan}:{server.server_port}/")
    print("Press Ctrl+C to stop.")
    if open_browser:
        threading.Timer(0.5, webbrowser.open, args=(url,)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        server.server_close()
        app.store.close()
