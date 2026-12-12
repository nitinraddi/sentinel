"""Prepare bounded clean-circuit reviews and standalone evidence reports."""

from datetime import UTC, datetime
from hashlib import sha256
from html import escape
import json
from pathlib import Path

from .benchmarks import DATA_DIR, catalog
from .detect import analyse
from .netlist import NetlistGraph, parse_bench, parse_structural_verilog
from .runs import run_metadata, write_json, write_text
from .schemas import DetectorConfig

RESULTS_DIR = Path("results")
DEMO_CIRCUITS = ("c17", "c7552")
_CONTEXT_LIMIT = 55


def list_circuits(data_dir: Path = DATA_DIR) -> list[dict]:
    """Describe the clean catalog without opening every netlist."""
    return [
        {"id": name, "inputs": row["inputs"], "outputs": row["outputs"],
         "gates": row.get("source_variant_gates", row["published_gates"])}
        for name, row in catalog(data_dir)["circuits"].items()
    ]


def _checked_circuit(name: str, data_dir: Path):
    records = catalog(data_dir)["circuits"]
    if name not in records:
        raise ValueError(f"unknown clean benchmark {name!r}")
    raw = (data_dir / f"{name}.bench").read_bytes()
    checksum = sha256(raw).hexdigest()
    if checksum != records[name].get("sha256"):
        raise ValueError(f"{name} does not match the pinned benchmark checksum")
    return parse_bench(raw.decode("utf-8-sig"), name=name), checksum


def _context_graph(graph: NetlistGraph, shortlist: list[str]) -> dict:
    """Return shortlisted gates and up to one immediate context layer."""
    selected = set(shortlist)
    neighbors = dict.fromkeys(
        child for net in shortlist for child in graph.fan_in[net] + graph.fan_out[net] if child not in selected
    )
    shown = selected | set(list(neighbors)[:_CONTEXT_LIMIT])
    nodes = []
    edges = []
    for net in graph.order:
        if net not in shown:
            continue
        gate = graph.drivers.get(net)
        kind = "flagged" if net in selected else "context" if gate else "input"
        nodes.append({"id": net, "kind": kind, "gate_type": gate.type.value if gate else "INPUT"})
        edges.extend({"source": net, "target": out} for out in graph.fan_out[net] if out in shown)
    return {"nodes": nodes, "edges": edges, "omitted_neighbors": max(len(neighbors) - _CONTEXT_LIMIT, 0)}


def read_result(path: Path) -> dict | None:
    """Return a saved record when it is present in the checkout."""
    try:
        return json.loads(path.read_bytes())
    except FileNotFoundError:
        return None


def saved_evidence(name: str, checksum: str, results_dir: Path = RESULTS_DIR) -> dict | None:
    """Use functional evidence only if it refers to the exact observed bytes."""
    record = read_result(results_dir / f"verification-{name}.json")
    if record is None or record["config"]["circuit_sha256"] != checksum:
        return None
    return record["evidence"]


def review_circuit(
    name: str, config: DetectorConfig, *, data_dir: Path = DATA_DIR, results_dir: Path = RESULTS_DIR,
) -> dict:
    """Run the blind ranking and attach display-only context and saved functional evidence."""
    circuit, checksum = _checked_circuit(name, data_dir)
    detection = analyse(circuit, config)
    graph = _context_graph(NetlistGraph(circuit), [gate.net for gate in detection.flagged])
    return {
        "circuit": {"id": name, "inputs": len(circuit.inputs), "outputs": len(circuit.outputs), "sha256": checksum},
        "detection": detection.model_dump(mode="json"), "graph": graph,
        "evidence": saved_evidence(name, checksum, results_dir),
    }


def saved_results(results_dir: Path = RESULTS_DIR) -> dict:
    """Load saved evaluation, scale, and supplementary synthetic records."""
    return {
        "evaluation": read_result(results_dir / "evaluation.json"),
        "scalability": read_result(results_dir / "scalability.json"),
        "layers": read_result(results_dir / "layers.json"),
        "synthetic": read_result(results_dir / "synthetic-evaluation.json"),
    }


def cache_demo(config: DetectorConfig, *, data_dir: Path = DATA_DIR, results_dir: Path = RESULTS_DIR) -> Path:
    """Save replayable reviews produced by the normal analysis workflow."""
    reviews = {name: review_circuit(name, config, data_dir=data_dir, results_dir=results_dir) for name in DEMO_CIRCUITS}
    payload = run_metadata(seed=config.seed, config=config.model_dump())
    payload.update({"recorded_at": datetime.now(UTC).isoformat(timespec="seconds"), "reviews": reviews})
    target = results_dir / "demo-cache.json"
    write_json(target, payload)
    return target


_STATIC_CSS = """
:root{color-scheme:light;font-family:system-ui,sans-serif;background:#e5e6e5;color:#212522}
body{max-width:1050px;margin:0 auto;padding:34px 20px 64px}header{text-align:center;margin-bottom:28px}
h1{font-size:clamp(2rem,6vw,3.3rem);letter-spacing:-.065em;margin:.22em 0}h2{margin:0 0 12px;font-size:1.2rem}p,li{line-height:1.55}
section{margin-bottom:12px;padding:16px 19px;border:1px solid #d6d9d2;border-radius:9px;background:#f8f8f4}
table{width:100%;min-width:530px;border-collapse:collapse}td,th{text-align:left;padding:11px;border-bottom:1px solid #d6d9d2;font-size:.88rem}
th{font-family:monospace;font-weight:400;background:#eceee8}.scroll{overflow:auto}.muted{color:#555e59;font-family:monospace}
"""


def write_static_report(name: str, output: Path, config: DetectorConfig) -> None:
    """Export a standalone HTML snapshot with no server, JavaScript, or web fonts."""
    path = Path(name)
    if path.suffix.lower() in (".bench", ".v"):
        if output.resolve() == path.resolve():
            raise ValueError("choose an output separate from the netlist")
        parse = parse_structural_verilog if path.suffix.lower() == ".v" else parse_bench
        circuit = parse(path.read_text(encoding="utf-8-sig"), name=path.stem)
        detection = analyse(circuit, config).model_dump(mode="json")
        evidence = None
    else:
        review = review_circuit(name, config)
        detection, evidence = review["detection"], review["evidence"]
    combined = []
    gates = []
    for row in detection["flagged"]:
        feature = row["features"]
        probability = feature["probability"]["method"]
        reasons = escape(" ".join(row["reasons"]))
        gates.append(f"<tr><td>{escape(row['net'])}</td><td>{row['score']:.4f}</td><td>{probability}</td><td>{reasons}</td></tr>")
        r = detection["review"][row["net"]]
        region = detection["power"]["regions"][r["region"] - 1]
        dynamic = region["dynamic_share"]
        dynamic_text = "undefined" if dynamic is None else f"{dynamic:.2%}"
        slack = "no output path" if r["slack"] is None else f"{r['slack']:.2f}"
        combined.append(f"""<section><h2>Region {r['region']} · {escape(row['net'])} ({r['type']})</h2>
<p>{escape(r['why'])}</p>
<p>Minority probability {r['minority_probability']:.5g} ({r['method']}) · rarity gain {r['gain_bits']:.3g} bits</p>
<p>Region power share {r['region_share']:.2%} · dynamic {dynamic_text} · leakage {region['leakage_share']:.2%}
· dormant but powered {r['dormant']} · outlier score {r['power_outlier']:.2f}</p>
<p>Slack {slack} · region delay {r['region_delay']:.2f} · timing outlier {r['timing_outlier']}</p>
<p>Region members {escape(', '.join(r['members']))} · {r['cone']} upstream nets · {r['reachable_outputs']} reachable outputs.
Functional influence {r['functional_influence']}.</p></section>""")
    cases = "<p>No saved explicit-vector evidence is available for this circuit.</p>"
    if evidence is not None:
        cases = "<ul>" + "".join(
            f"<li>{escape(case['case_id'])} · {escape(case['status'])} · "
            + escape(", ".join(f"{net}={bit}" for net, bit in case["scalar_outputs"].items())) + "</li>"
            for case in evidence["cases"]
        ) + "</ul>"
    evaluation = saved_results()["evaluation"]
    clean_results = "<p>No saved evaluation is available.</p>"
    if evaluation:
        rules = evaluation["methods"]["rules"]
        summary = rules["clean_summary"]
        clean_results = (
            f"<p>Rules raised alarms on {summary['alarmed_circuits']} of {summary['circuits']} clean circuits. "
            f"The cutoff reached the score ceiling for {rules['circuits_at_score_ceiling']} circuits.</p>"
        )
    write_text(output, f"""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>SENTINEL · {escape(name)}</title><style>{_STATIC_CSS}</style><body>
<header><div class="muted">SENTINEL · Offline report</div><h1>{escape(name)} circuit review</h1>
<p>{detection['gates_examined']} gates screened · {len(gates)} gates shortlisted</p></header>
<section><h2>Ranked gates</h2><div class="scroll"><table><thead><tr><th>Net</th><th>Score</th><th>Probability method</th><th>Reasons</th></tr></thead>
<tbody>{''.join(gates)}</tbody></table></div></section>
<section><h2>Combined review</h2><p>Relative-unit model from the netlist. Not a measurement of a physical chip.</p>
<p>Critical delay {detection['timing']['critical_delay']:.2f} relative units · {detection['timing']['near_paths']} near-critical paths</p></section>
{''.join(combined)}
<section><h2>Explicit-vector verification</h2>{cases}</section>
<section><h2>Clean-benchmark evaluation</h2>{clean_results}</section>
<section><h2>Limitations</h2><p>Ranks prioritize review. Estimates assume uniform independent primary inputs. An unobserved sampled state has a rough resolution of 1/N.</p>
<p>This review covers combinational digital netlists and supplied input vectors. Screening aid. Not a proof of malicious intent. No independent Trojan benchmark has been evaluated.</p></section>
</body></html>
""")
