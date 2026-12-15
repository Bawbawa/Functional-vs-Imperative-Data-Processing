"""Web interface: request handlers, strict JSON, HTTP routing, and both-paradigm runs."""

import json
import math
import threading
import urllib.error
import urllib.request
from pathlib import Path

import pandas as pd
import pytest

from application.comparison import compare_results
from bootstrap import create_processing_style, create_runtime
from presentation.interactive import offer_aggregation_chart
from presentation.web import (
    RequestError,
    WebApplication,
    create_server,
    frame_payload,
    to_json_value,
)
from webapp import build_app

FIXTURES = Path("tests/fixtures")
DEMO = json.loads(Path("config/demo.json").read_text(encoding="utf-8"))


@pytest.fixture
def app():
    application = WebApplication(
        runtimes={name: create_runtime(name) for name in ("functional", "imperative")},
        samples={"sales.csv": FIXTURES / "sales.csv"},
        demo_spec=DEMO,
    )
    yield application
    application.store.close()


def test_json_conversion_is_strict_and_readable():
    frame = pd.DataFrame(
        {
            "day": pd.to_datetime(["2026-01-05", None]),
            "value": [math.inf, float("nan")],
            "count": pd.array([1, None], dtype="Int64"),
        }
    )
    payload = frame_payload(frame)
    assert payload["rows"] == [["2026-01-05", None, 1], [None, None, None]]
    assert to_json_value(pd.Timestamp("2026-01-05 10:30")) == "2026-01-05T10:30:00"
    json.dumps(payload, allow_nan=False)


def test_preview_describes_standardized_columns_and_gaps(app):
    source = app.add_sample({"name": "sales.csv"})
    preview = app.preview({"dataset_id": source["dataset_id"]})
    columns = {column["name"]: column for column in preview["columns"]}
    assert preview["rows"] == 8
    assert columns["order_date"]["kind"] == "date"
    assert columns["sales"] == {
        "name": "sales",
        "kind": "number",
        "missing": 1,
        "missing_type": "numerical",
        "distinct": 7,
        "span_days": None,
    }
    assert columns["region"]["distinct"] == 3
    assert columns["order_date"]["span_days"] == 17
    assert columns["region"]["missing_type"] == "categorical"
    raw = app.preview({"dataset_id": source["dataset_id"], "standardize": False})
    assert " SALES " in [column["name"] for column in raw["columns"]]


def test_run_both_matches_batch_results(app):
    source = app.add_sample({"name": "sales.csv"})
    response = app.run({"dataset_id": source["dataset_id"], "paradigm": "both", "spec": DEMO})
    assert response["compared"] is True
    assert response["differences"] == []
    assert [run["paradigm"] for run in response["runs"]] == ["functional", "imperative"]
    result = response["result"]
    assert result["summary"]["sales"]["mean"] == pytest.approx(514.9457142857143)
    assert result["correlation"] == pytest.approx(-0.419419198867202)
    assert result["aggregation"]["columns"] == ["region", "sum_sales"]
    json.dumps(to_json_value(response), allow_nan=False)


def test_profile_compares_stages_memory_and_complexity(app):
    source = app.add_sample({"name": "sales.csv"})
    profile = app.profile({"dataset_id": source["dataset_id"], "spec": DEMO})
    assert profile["symbols"] == {"n": 8, "m": 7, "k": 1, "f": 2, "c": 2, "g": 4, "s": 2, "p": 8}
    for name in ("functional", "imperative"):
        measured = profile["paradigms"][name]
        assert measured["peak_bytes"] > 0 and "result" not in measured
        for stage in (entry["stage"] for entry in measured["stages"]):
            assert profile["complexity"][name][stage]["time"].startswith("O(")
    assert profile["complexity"]["functional"]["missing"]["time"].startswith("O(f·n·m)")
    json.dumps(to_json_value(profile), allow_nan=False)

    removal = app.profile({"dataset_id": source["dataset_id"], "spec": {"missing": "remove_rows"}})
    technique = removal["complexity"]["functional"]["missing"]["technique"]
    assert technique.startswith("dropna")


def test_scaling_endpoint_reports_points_and_growth(app, monkeypatch):
    import presentation.web as web

    original = web.measure_scaling

    def quick(styles, dataset, spec):
        return original(styles, dataset, spec, budget_seconds=8, min_rows=16, max_sizes=3)

    monkeypatch.setattr(web, "measure_scaling", quick)
    source = app.add_sample({"name": "sales.csv"})
    scaling = app.scaling({"dataset_id": source["dataset_id"], "spec": DEMO})
    assert scaling["base_rows"] == 8 and scaling["points"][0]["rows"] == 16
    json.dumps(to_json_value(scaling), allow_nan=False)


def test_form_text_filter_values_are_typed_for_both_paradigms(app):
    source = app.add_sample({"name": "sales.csv"})
    spec = {
        "filters": [
            {"column": "order_date", "operator": ">", "value": "2026-01-10"},
            {"column": "quantity", "operator": ">=", "value": "1"},
        ]
    }
    response = app.run({"dataset_id": source["dataset_id"], "paradigm": "both", "spec": spec})
    assert response["differences"] == []
    assert response["result"]["data"]["total_rows"] == 5
    assert response["spec"]["filters"][1]["value"] == 1.0


def test_run_reports_readable_errors(app):
    source = app.add_sample({"name": "sales.csv"})
    bad_value = {"filters": [{"column": "sales", "operator": ">", "value": "abc"}]}
    with pytest.raises(ValueError, match="does not fit column 'sales'"):
        app.run({"dataset_id": source["dataset_id"], "spec": bad_value})
    with pytest.raises(ValueError, match="filter condition"):
        app.run({"dataset_id": source["dataset_id"], "spec": {"filters": [{"column": "x"}]}})
    with pytest.raises(RequestError, match="Unknown processing style"):
        app.run({"dataset_id": source["dataset_id"], "paradigm": "logic", "spec": {}})
    with pytest.raises(RequestError, match="Unknown dataset"):
        app.preview({"dataset_id": "missing"})


def test_uploads_are_validated_and_removed_on_close(app):
    with pytest.raises(ValueError, match="Unsupported dataset extension"):
        app.add_upload("notes.txt", b"hello")
    with pytest.raises(RequestError, match="empty"):
        app.add_upload("data.csv", b"")
    source = app.add_upload("../../evil name.csv", b"a,b\n1,2\n")
    stored = app.store.path(source["dataset_id"])
    assert stored.parent == app.store.root
    assert source["name"] == "evil name.csv"
    app.store.close()
    assert not app.store.root.exists()


def test_launcher_offers_a_populated_multi_table_database():
    app = build_app()
    try:
        source = app.add_sample({"name": "demo_sales.db"})
        assert source["tables"] == ["sales", "sales_regions"]
        response = app.run(
            {"dataset_id": source["dataset_id"], "table": "sales", "paradigm": "both", "spec": DEMO}
        )
        assert response["differences"] == []
    finally:
        app.store.close()


def test_second_server_cannot_bind_a_busy_port(app):
    blocker = create_server(app, port=0)
    try:
        with pytest.raises(OSError):
            create_server(app, port=blocker.server_port).server_close()
    finally:
        blocker.server_close()


def test_busy_port_exits_cleanly_and_removes_temp_folder(app, monkeypatch):
    import presentation.web as web

    def busy(*args, **kwargs):
        raise OSError(10048, "Only one usage of each socket address is normally permitted")

    monkeypatch.setattr(web, "create_server", busy)
    other = WebApplication(runtimes=app.runtimes)
    with pytest.raises(SystemExit, match="Choose another port"):
        web.serve(other, port=8000, open_browser=False)
    assert not other.store.root.exists()


@pytest.mark.parametrize("paradigm", ["functional", "imperative"])
def test_cli_config_with_text_date_filter_works_for_both_paradigms(tmp_path, paradigm):
    from presentation.cli import main

    config = tmp_path / "pipeline.json"
    config.write_text(
        json.dumps(
            {
                "filters": [
                    {"column": "order_date", "operator": ">", "value": "2026-01-10"},
                    {"column": "quantity", "operator": ">=", "value": "1"},
                ]
            }
        ),
        encoding="utf-8",
    )
    output = tmp_path / "out"
    main(
        create_runtime(paradigm),
        [str(FIXTURES / "sales.csv"), "--config", str(config), "--output", str(output)],
    )
    assert len(pd.read_csv(output / "processed.csv")) == 5


def test_compare_results_reports_differences():
    data = pd.DataFrame({"sales": [1.0, 2.0]})
    style = create_processing_style("functional")
    spec = {"analysis": {"columns": ["sales"]}}
    left = style.pipeline(data, spec)
    right = style.pipeline(data.assign(sales=[1.0, 3.0]), spec)
    assert compare_results(left, left) == []
    assert any(item.startswith("data") for item in compare_results(left, right))
    assert "summary.sales.mean differs" in compare_results(left, right)


def _request(base, path, body=None, raw=False, headers=None):
    data = None if body is None else body if raw else json.dumps(body).encode()
    request = urllib.request.Request(base + path, data=data, headers=headers or {})
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return response.status, response.headers, response.read()
    except urllib.error.HTTPError as error:
        with error:
            return error.code, error.headers, error.read()


def test_http_routes(app):
    server = create_server(app, port=0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_port}"
    try:
        status, headers, body = _request(base, "/")
        assert status == 200 and headers["Content-Type"].startswith("text/html")
        assert b"Functional" in body
        status, _, body = _request(base, "/api/info")
        assert json.loads(body)["paradigms"] == ["functional", "imperative"]

        status, _, body = _request(base, "/api/upload?name=data.csv", b"Sales\n10\n20\n", raw=True)
        source = json.loads(body)
        assert status == 200 and source["format"] == "csv"
        status, _, body = _request(
            base, "/api/run", {"dataset_id": source["dataset_id"], "spec": {"filters": "x"}}
        )
        assert status == 400 and "filters" in json.loads(body)["error"]
        status, _, body = _request(
            base,
            "/api/run",
            {"dataset_id": source["dataset_id"], "spec": {"analysis": {"columns": ["sales"]}}},
        )
        assert status == 200
        assert json.loads(body)["result"]["summary"]["sales"]["mean"] == 15.0

        assert _request(base, "/api/run", b"{not json", raw=True)[0] == 400
        assert _request(base, "/api/nothing", {})[0] == 404
        assert _request(base, "/", headers={"Host": "evil.example"})[0] == 403
        other_site = {"Origin": "http://evil.example"}
        assert _request(base, "/api/sample", {"name": "sales.csv"}, headers=other_site)[0] == 403
        same_site = {"Origin": base}
        assert _request(base, "/api/sample", {"name": "sales.csv"}, headers=same_site)[0] == 200
        status, _, body = _request(
            base, "/api/run", {"dataset_id": source["dataset_id"], "paradigm": []}
        )
        assert status == 400 and "Unknown processing style" in json.loads(body)["error"]
    finally:
        server.shutdown()
        server.server_close()


def test_any_host_mode_serves_other_devices(app):
    server = create_server(app, port=0, allow_any_host=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_port}"
    lan = {"Host": "192.168.1.20:8000", "Origin": "http://192.168.1.20:8000"}
    try:
        assert _request(base, "/", headers={"Host": "192.168.1.20:8000"})[0] == 200
        assert _request(base, "/api/sample", {"name": "sales.csv"}, headers=lan)[0] == 200
    finally:
        server.shutdown()
        server.server_close()


def test_settings_that_do_not_fit_the_data_are_client_errors(app):
    source = app.add_sample({"name": "sales.csv"})
    bad_specs = [
        {
            "computed_columns": [
                {"type": "arithmetic", "name": "x", "left": "region", "operator": "+", "right": 1}
            ]
        },
        {"filters": [{"column": ["sales"], "operator": ">", "value": 1}]},
        {"filters": [{"column": "sales", "operator": ">", "value": None}]},
    ]
    for spec in bad_specs:
        with pytest.raises(ValueError):
            app.run({"dataset_id": source["dataset_id"], "spec": spec})
    with pytest.raises(RequestError):
        app.add_sample({"name": ["sales.csv"]})


def test_refusals_with_large_unread_bodies_still_reach_the_client(app):
    """Answering before reading the body made Windows reset the connection."""
    import http.client

    server = create_server(app, port=0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    body = b'{"padding": "' + b"x" * 4_000_000 + b'"}'
    try:
        for path, headers, expected in [
            ("/api/nothing", {}, 404),
            ("/api/run", {"Origin": "http://evil.example"}, 403),
        ]:
            for _ in range(3):
                connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=10)
                connection.request("POST", path, body=body, headers=headers)
                response = connection.getresponse()
                assert response.status == expected
                response.read()
                connection.close()
    finally:
        server.shutdown()
        server.server_close()


def test_negative_content_length_is_rejected(app):
    import http.client

    server = create_server(app, port=0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=10)
        connection.putrequest("POST", "/api/run")
        connection.putheader("Content-Length", "-1")
        connection.endheaders()
        response = connection.getresponse()
        assert response.status == 400
        response.read()
        connection.close()
    finally:
        server.shutdown()
        server.server_close()


def test_interactive_offers_aggregation_bar_chart(tmp_path, monkeypatch):
    calls = []
    frame = pd.DataFrame({"region": ["a", "b"], "sum_sales": [1.0, 2.0]})
    target = tmp_path / "aggregation.png"
    monkeypatch.setattr("builtins.input", lambda prompt="": str(target))
    offer_aggregation_chart(frame, lambda *args: calls.append(args))
    assert calls == [(frame, "region", "sum_sales", str(target), "bar")]
    monkeypatch.setattr("builtins.input", lambda prompt="": "")
    offer_aggregation_chart(frame, lambda *args: calls.append(args))
    offer_aggregation_chart(None, lambda *args: calls.append(args))
    assert len(calls) == 1
