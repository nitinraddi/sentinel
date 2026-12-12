"""Measure the clean BENCH workload without changing circuits or inputs."""

from collections.abc import Callable
from datetime import UTC, datetime
from hashlib import sha256
from io import StringIO
from pathlib import Path
from platform import platform, python_version
from statistics import median
from time import perf_counter_ns
import tracemalloc

import numpy as np

from sentinel.benchmarks import DATA_DIR, audit_benchmarks
from sentinel.detect import analyse
from sentinel.detect.features import extract_features
from sentinel.detect.power import power_model
from sentinel.detect.timing import timing_model
from sentinel.netlist import NetlistGraph, parse_bench
from sentinel.runs import run_metadata, write_json, write_text
from sentinel.schemas import DetectorConfig
from sentinel.sim import evaluate_packed, sampled_probabilities
from sentinel.sim.packed import WORD_BITS

_OPERATIONS = {
    "parse": "Parse and validate",
    "packed": "Packed gate evaluation",
    "sampling": "Probability sampling",
    "ranking": "Full review",
    "power": "Power model",
    "timing": "Static timing",
}


def _measure(operation: Callable[[], object], repeats: int) -> dict:
    """Measure elapsed time and allocator-tracked peak memory in separate runs."""
    times = []
    operation()
    for _ in range(repeats):
        start = perf_counter_ns()
        operation()
        times.append(perf_counter_ns() - start)

    tracemalloc.start()
    try:
        operation()
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    return {"elapsed_ns": times, "median_elapsed_ns": median(times), "peak_traced_bytes": peak}


def profile_suite(
    config: DetectorConfig, *, data_dir: Path = DATA_DIR, circuit_names: tuple[str, ...] = (),
    vector_count: int = 16384, repeats: int = 3,
) -> dict:
    """Run fixed-size workloads over checked clean benchmark files."""
    if repeats < 1:
        raise ValueError("repeats must be positive")
    if vector_count < WORD_BITS or vector_count % WORD_BITS:
        raise ValueError(f"vector count must be a positive multiple of {WORD_BITS}")

    audit = audit_benchmarks(data_dir, require_checksums=True)["circuits"]
    names = tuple(dict.fromkeys(circuit_names)) or tuple(audit)
    if unknown := set(names) - audit.keys():
        raise ValueError(f"unknown clean benchmark names {sorted(unknown)}")
    rows = []
    for name in sorted(names, key=lambda candidate: (audit[candidate]["gates"], candidate)):
        path = data_dir / f"{name}.bench"
        contents = path.read_bytes()
        checksum = sha256(contents).hexdigest()
        if checksum != audit[name]["sha256"]:
            raise ValueError(f"{path} changed since benchmark validation")
        text = contents.decode("utf-8-sig")
        circuit = parse_bench(text, name=name)
        graph = NetlistGraph(circuit)
        gates = [graph.drivers[net] for net in graph.order if net in graph.drivers]
        rng = np.random.PCG64(config.seed)
        packed_inputs = {net: rng.random_raw(vector_count // WORD_BITS) for net in circuit.inputs}
        features = extract_features(graph, config)
        regions = analyse(circuit, config).regions
        operations = {
            "power": lambda: power_model(graph, features, regions, config),
            "timing": lambda: timing_model(graph, features, regions),
            "parse": lambda: parse_bench(text, name=name),
            "packed": lambda: evaluate_packed(gates, packed_inputs),
            "sampling": lambda: sampled_probabilities(graph, n_samples=vector_count, seed=config.seed),
            "ranking": lambda: analyse(circuit, config),
        }
        rows.append({
            "circuit_id": name,
            "gates": len(gates),
            "sha256": checksum,
            "operations": {kind: _measure(operation, repeats) for kind, operation in operations.items()},
        })
    return {
        **run_metadata(seed=config.seed, config={
            "benchmark_dir": data_dir.as_posix(), "vector_count": vector_count, "repeats": repeats,
            "detector": config.model_dump(), "memory_measurement": "peak tracemalloc bytes in a separate invocation",
        }),
        "measured_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "environment": {"python": python_version(), "numpy": np.__version__, "platform": platform()},
        "circuits": rows,
        "not_run": {"flagged_gate_check": "The automated activation and forcing check was skipped."},
    }


def _chart(report: dict) -> str:
    try:
        from matplotlib import rc_context
        from matplotlib.figure import Figure
    except ModuleNotFoundError as exc:
        raise ValueError('install the evaluation chart dependency with python -m pip install -e ".[eval]"') from exc

    colors = ("#126987", "#AE562F", "#527D36", "#7652A2", "#BC4774", "#257C76")
    rows = report["circuits"]
    with rc_context({"svg.hashsalt": "sentinel-scalability", "svg.fonttype": "none", "font.family": "DejaVu Sans"}):
        figure = Figure(figsize=(10.8, 5.1), layout="constrained", facecolor="white")
        elapsed, memory = figure.subplots(ncols=2)
        figure.suptitle("Scalability on clean ISCAS’85 benchmarks", fontweight="bold", fontsize=16)
        gates = [row["gates"] for row in rows]
        for (kind, label), color in zip(_OPERATIONS.items(), colors):
            times = [row["operations"][kind]["median_elapsed_ns"] / 1_000_000 for row in rows]
            peaks = [row["operations"][kind]["peak_traced_bytes"] / 1024 for row in rows]
            elapsed.plot(gates, times, marker="o", color=color, label=label)
            memory.plot(gates, peaks, marker="o", color=color, label=label)
        for panel, label in ((elapsed, "Median wall time (ms)"), (memory, "Peak tracked allocations (KiB)")):
            panel.set(xscale="log", yscale="log", xlabel="Gate count", ylabel=label)
            panel.grid(alpha=.22)
            panel.spines[["top", "right"]].set_visible(False)
        elapsed.legend(loc="upper left", frameon=False, fontsize=8)
        buffer = StringIO()
        figure.savefig(buffer, format="svg", metadata={"Date": None, "Title": "Scalability on clean benchmarks"})
    return "\n".join(line.rstrip() for line in buffer.getvalue().splitlines()) + "\n"


def write_profile(output_dir: Path, report: dict) -> None:
    """Write matching raw measurements and a chart."""
    chart = _chart(report)
    write_json(output_dir / "scalability.json", report)
    write_text(output_dir / "scalability.svg", chart)
