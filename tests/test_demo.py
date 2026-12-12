from pathlib import Path

import pytest

from sentinel.cli import load_detector_config
from sentinel.demo import cache_demo, read_result, review_circuit, write_static_report


@pytest.fixture(scope="module")
def config():
    return load_detector_config(None)


def test_review_is_bounded_and_evidence_matches_known_circuit(config):
    c17 = review_circuit("c17", config)
    assert c17["evidence"]["circuit_id"] == "c17"
    large = review_circuit("c7552", config)
    assert large["evidence"] is None
    assert len(large["graph"]["nodes"]) <= 55 + config.top_k
    ids = {node["id"] for node in large["graph"]["nodes"]}
    assert ids.issuperset(gate["net"] for gate in large["detection"]["flagged"])
    assert all(edge["source"] in ids and edge["target"] in ids for edge in large["graph"]["edges"])


def test_static_report_needs_no_network(config, tmp_path):
    output = tmp_path / "c17.html"
    write_static_report("c17", output, config)
    text = output.read_text(encoding="utf-8")
    assert "c17 circuit review" in text and "all-zero-inputs" in text
    assert "<script" not in text and "https://" not in text


def test_api_keeps_labels_out_and_lists_saved_results(config, tmp_path):
    pytest.importorskip("fastapi")
    pytest.importorskip("httpx")
    from fastapi.testclient import TestClient
    from sentinel.api.app import create_app

    client = TestClient(create_app(config, results_dir=tmp_path))
    assert client.get("/api/circuits/c17").json()["gates"] == 6
    assert client.get("/api/circuits/c17/evidence").json()["status"] == "not run"
    assert client.get("/api/circuits/unknown").status_code == 404
    assert client.post("/api/analyse", json={"circuit_id": "c17", "labels": {}}).status_code == 422
    assert client.post("/api/analyse", json={"circuit_id": "c17", "top_k": 26}).status_code == 422
    assert client.post("/api/analyse", json={"circuit_id": "../c17"}).status_code == 404
    response = client.post("/api/analyse", json={"circuit_id": "c17", "top_k": 2})
    assert response.status_code == 200
    assert len(response.json()["detection"]["flagged"]) == 2
    assert client.get("/api/cache").status_code == 404
    saved = cache_demo(config, results_dir=tmp_path)
    assert isinstance(saved, Path)
    stored = read_result(saved)
    assert client.get("/api/cache").json() == stored
    assert stored["recorded_at"].endswith("+00:00")
    assert set(stored["reviews"]) == {"c17", "c7552"}
    assert client.get("/api/results").json() == {"evaluation": None, "scalability": None, "synthetic": None, "layers": None}
    assert client.get("/api/figures/unlisted").status_code == 404


def test_local_report_covers_estimates(config, tmp_path):
    circuit = tmp_path / "local.bench"
    circuit.write_text("INPUT(a)\nOUTPUT(z)\nz=NOT(a)\n")
    output = tmp_path / "local.html"
    write_static_report(str(circuit), output, config)
    report = output.read_text(encoding="utf-8")
    assert "Region power share" in report and "Critical delay" in report
    assert "Functional influence not checked" in report
    assert "Not a measurement of a physical chip" in report
