"""Serve the bundled interface and a small clean-benchmark API."""

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from sentinel.benchmarks import DATA_DIR, catalog
from sentinel.demo import RESULTS_DIR, list_circuits, read_result, review_circuit, saved_evidence, saved_results
from sentinel.schemas import DetectorConfig

_WEB_ROOT = Path(__file__).resolve().parents[1] / "web"
_FIGURES = {"clean-false-alarms", "scalability"}


class AnalysisRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    circuit_id: str
    top_k: int | None = Field(default=None, ge=1, le=25)


def create_app(config: DetectorConfig, *, data_dir: Path = DATA_DIR, results_dir: Path = RESULTS_DIR) -> FastAPI:
    """Build a local application with explicit directories and detector settings."""
    app = FastAPI(title="SENTINEL", docs_url=None, redoc_url=None)
    circuits = {row["id"]: row for row in list_circuits(data_dir)}

    @app.get("/api/circuits")
    def get_circuits():
        return list(circuits.values())

    @app.get("/api/circuits/{name}")
    def get_circuit(name: str):
        if name not in circuits:
            raise HTTPException(404, "Unknown clean benchmark")
        return circuits[name]

    @app.get("/api/circuits/{name}/evidence")
    def get_evidence(name: str):
        if name not in circuits:
            raise HTTPException(404, "Unknown clean benchmark")
        checksum = catalog(data_dir)["circuits"][name]["sha256"]
        report = saved_evidence(name, checksum, results_dir)
        return {"status": "recorded" if report is not None else "not run", "evidence": report}

    @app.post("/api/analyse")
    def post_analysis(request: AnalysisRequest):
        if request.circuit_id not in circuits:
            raise HTTPException(404, "Unknown clean benchmark")
        chosen = config.model_copy(update={"top_k": min(request.top_k or config.top_k, 25)})
        try:
            return review_circuit(request.circuit_id, chosen, data_dir=data_dir, results_dir=results_dir)
        except (OSError, ValueError) as exc:
            raise HTTPException(409, str(exc)) from exc

    @app.get("/api/cache")
    def get_cache():
        cached = read_result(results_dir / "demo-cache.json")
        if cached is None:
            raise HTTPException(404, "No recorded demo runs. Run sentinel cache-demo to create them.")
        return cached

    @app.get("/api/results")
    def get_results():
        return saved_results(results_dir)

    @app.get("/api/figures/{name}")
    def get_figure(name: str):
        if name not in _FIGURES or not (results_dir / f"{name}.svg").is_file():
            raise HTTPException(404, "Figure unavailable")
        return FileResponse(results_dir / f"{name}.svg", media_type="image/svg+xml")

    if (_WEB_ROOT / "assets").is_dir():
        app.mount("/assets", StaticFiles(directory=_WEB_ROOT / "assets"), name="assets")

    @app.get("/", include_in_schema=False)
    def get_dashboard():
        index = _WEB_ROOT / "index.html"
        if not index.is_file():
            raise HTTPException(503, "Dashboard bundle unavailable. Build it with npm run build in web/.")
        return FileResponse(index, media_type="text/html")

    return app
