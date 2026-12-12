import pytest

from sentinel.benchmarks import DATA_DIR
from sentinel.cli import load_detector_config
from sentinel.detect import analyse
from sentinel.netlist import load_bench


def test_activity_and_region_sums():
    result = analyse(load_bench(DATA_DIR / "c17.bench"), load_detector_config(None))
    power = result.power
    assert power["gates"]["10"]["expected"] == .375
    assert all(row["difference"] < .025 for row in power["gates"].values())
    for key in ("dynamic", "leakage", "total"):
        assert sum(r[key] for r in power["regions"]) == pytest.approx(power["circuit"][key])
        assert sum(r[key + "_share"] for r in power["regions"]) == pytest.approx(1)


def test_api_rejects_comparison(tmp_path):
    pytest.importorskip("httpx")
    pytest.importorskip("fastapi")
    from fastapi.testclient import TestClient
    from sentinel.api.app import create_app
    client = TestClient(create_app(load_detector_config(None), results_dir=tmp_path))
    request = {"circuit_id": "c17"}
    assert client.post("/api/analyse", json={**request, "comparison": True}).status_code == 422
    result = client.post("/api/analyse", json=request).json()["detection"]
    assert "power" in result and "comparison" not in result
