import ast
import json
import re
from importlib.resources import files
from pathlib import Path

import pytest

from sentinel.benchmarks import DATA_DIR
from sentinel.cli import main
from sentinel.detect import analyse
from sentinel.netlist import load_bench, parse_bench, write_bench
from sentinel.schemas import DetectionResult, DetectorConfig


@pytest.fixture(scope="module")
def config():
    settings = files("sentinel").joinpath("detector_defaults.json").read_text(encoding="utf-8")
    return DetectorConfig.model_validate_json(settings)


def test_c17_features_and_reasons(config):
    circuit = load_bench(DATA_DIR / "c17.bench")
    report = analyse(circuit, config)
    gates = {gate.net: gate for gate in report.flagged}
    assert set(gates) == {gate.out for gate in circuit.gates}
    assert report.probability_methods == {"exact": 6, "propagated": 0, "sampled": 6}
    assert all(gate.reasons and gate.score == pytest.approx(sum(gate.contributions.values())) for gate in gates.values())
    assert [gate.score for gate in report.flagged] == sorted((gate.score for gate in gates.values()), reverse=True)
    assert gates["11"].features.reachable_outputs == 2
    assert gates["11"].features.output_paths == 3
    assert gates["11"].features.distance_to_output == 2
    assert gates["11"].features.all_paths_via_and_or
    assert not gates["11"].features.all_paths_via_parity
    assert gates["22"].features.cone_primary_inputs == 4
    assert gates["22"].features.cone_size == 7
    assert gates["22"].features.shared_cone_fraction == 2 / 7
    assert gates["22"].features.sampled_probability.n_samples == config.sample_count
    assert gates["22"].features.probability.value == .5625


def test_regions_include_direction_and_separate_components(config):
    circuit = parse_bench("""INPUT(a)
INPUT(b)
OUTPUT(y)
OUTPUT(z)
i = OR(a,b)
y = XOR(i,b)
z = AND(a,b)
dead = NOT(a)
""")
    result = analyse(circuit, config)
    assert {frozenset(region.nets) for region in result.regions} == {
        frozenset({"i", "y"}), frozenset({"z"}), frozenset({"dead"}),
    }
    region = next(region for region in result.regions if "i" in region.nets)
    assert [(edge.source, edge.target) for edge in region.edges] == [("i", "y")]
    i = next(gate.features for gate in result.flagged if gate.net == "i")
    dead = next(gate.features for gate in result.flagged if gate.net == "dead")
    assert i.all_paths_via_parity and not i.all_paths_via_and_or
    assert dead.distance_to_output is None and dead.output_paths == 0


def test_propagated_and_sampled_are_separately_reported(config):
    circuit = parse_bench("INPUT(a)\nINPUT(b)\nOUTPUT(z)\nOUTPUT(o)\nz=XOR(a,a)\no=NAND(a,b)")
    settings = config.model_copy(update={"max_exact_inputs": 1})
    result = analyse(circuit, settings)
    gates = {gate.net: gate for gate in result.flagged}
    assert gates["z"].score == 0
    assert gates["z"].features.probability.method == "exact"
    assert gates["z"].features.sampled_probability.zero_hits
    assert gates["z"].features.sample_difference is None
    assert gates["o"].features.probability.method == "propagated"
    assert gates["o"].features.sampled_probability.method == "sampled"
    assert gates["o"].features.sample_difference is not None


@pytest.mark.parametrize("method", ["rules", "rarity", "random"])
def test_rankings_ignore_gate_declaration_order_and_honor_limit(config, method):
    circuit = load_bench(DATA_DIR / "c17.bench")
    reversed_gates = circuit.model_copy(update={"gates": circuit.gates[::-1]})
    settings = config.model_copy(update={"top_k": 3})
    result = analyse(circuit, settings, method=method)
    assert analyse(reversed_gates, settings, method=method) == result
    assert len(result.flagged) == 3
    assert result.model_info.method == method


def test_analysis_cli_matches_with_and_without_sidecars(tmp_path):
    # Use c17 under caller-chosen signal IDs, with no map in the analyser's input.
    original = load_bench(DATA_DIR / "c17.bench")
    bench = write_bench(original)
    renamed = re.sub(r"\b\d+\b", lambda match: f"wire{int(match[0]) * 17}", bench)
    circuit = tmp_path / "example.bench"
    circuit.write_text(renamed, encoding="utf-8")
    labels = tmp_path / "labels.json"
    labels.write_text("labels are inaccessible to the detector", encoding="utf-8")
    review = tmp_path / "example.review.json"
    review.write_text("review is inaccessible to the detector", encoding="utf-8")
    output = tmp_path / "result.json"
    args = ["analyse", str(circuit), "--output", str(output)]
    assert main(args) == 0
    before = output.read_bytes()
    labels.unlink()
    review.unlink()
    assert main(args) == 0
    assert before == output.read_bytes()
    report = DetectionResult.model_validate(json.loads(before)["detection"])
    assert all(gate.net.startswith("wire") for gate in report.flagged)


def test_detector_does_not_import_evaluation_or_labels():
    forbidden_modules = {"eval", "generator", "synthetic", "labels", "benchmarks", "cli", "runs"}
    forbidden_names = {"ReviewAnnotation", "load_bench"}
    folder = Path(__file__).resolve().parents[1] / "src" / "sentinel" / "detect"
    for path in folder.rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module:
                assert not forbidden_modules.intersection(node.module.split(".")), path
            if isinstance(node, (ast.ImportFrom, ast.Import)):
                for alias in node.names:
                    assert not (forbidden_modules | forbidden_names).intersection(alias.name.split(".")), path
