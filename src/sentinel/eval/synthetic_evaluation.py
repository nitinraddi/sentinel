"""Evaluate synthetic fixtures separately from independent positive benchmarks."""

from collections import defaultdict
from hashlib import sha256
import json
import math
from pathlib import Path

from sentinel.benchmarks import DATA_DIR, catalog
from sentinel.detect.features import extract_features
from sentinel.eval.detection_metrics import HeldOutCase, summarize_detection
from sentinel.eval.evaluation import _score_features, evaluate
from sentinel.netlist import NetlistGraph, parse_bench
from sentinel.runs import run_metadata, write_json, write_text
from sentinel.schemas import DetectorConfig, Probability

_RARITY_BINS = (
    ("common", 1e-2, math.inf),
    ("uncommon", 1e-4, 1e-2),
    ("rare", 1e-6, 1e-4),
    ("very_rare", 0.0, 1e-6),
)


def _bin(probability: dict) -> str:
    estimate = Probability.model_validate({key: value for key, value in probability.items() if key in Probability.model_fields})
    if estimate.value is None:
        return "unresolved_sampled"
    for name, lower, upper in _RARITY_BINS:
        if lower <= estimate.value < upper:
            return name
    return "endpoint_probability"


def _load_fixtures(root: Path, data_dir: Path) -> list[dict]:
    catalog_data = catalog(data_dir)
    clean_groups = {
        base: entry.get("equivalence_group", base)
        for base, entry in catalog_data["circuits"].items()
    }
    files = sorted(root.glob("*.bench"))
    labels = {path.name.removesuffix(".labels.json"): path for path in root.glob("*.labels.json")}
    circuits = {path.stem: path for path in files}
    if not files:
        raise ValueError(f"{root} contains no synthetic `.bench` fixtures")
    if circuits.keys() != labels.keys():
        raise ValueError("each synthetic `.bench` file needs one matching `.labels.json` file")

    fixtures = []
    for case_id, circuit_path in sorted(circuits.items()):
        raw = circuit_path.read_bytes()
        if b"synthetic-evaluation" not in raw:
            raise ValueError(f"{circuit_path}: missing the synthetic-evaluation marker")
        label_path = labels[case_id]
        record = json.loads(label_path.read_bytes())
        if record.get("dataset_kind") != "synthetic-evaluation" or record.get("circuit_id") != case_id:
            raise ValueError(f"{label_path}: invalid synthetic label metadata")
        if sha256(raw).hexdigest() != record.get("circuit_sha256"):
            raise ValueError(f"{circuit_path}: bytes do not match the separate labels")
        base = record.get("base_circuit")
        if base not in clean_groups:
            raise ValueError(f"{label_path}: base circuit {base!r} is not in the pinned ISCAS'85 catalog")
        group = clean_groups[base]
        if record.get("equivalence_group") != group:
            raise ValueError(f"{label_path}: derived cases must inherit equivalence group {group!r}")

        circuit = parse_bench(raw.decode("utf-8-sig"), name=case_id)
        graph = NetlistGraph(circuit)
        trigger = record.get("trigger", {})
        probability_data = trigger.get("probability", {})
        probability = Probability.model_validate({
            key: value for key, value in probability_data.items() if key in Probability.model_fields
        })
        added = record.get("added_gates", [])
        added_nets = [gate.get("net") for gate in added]
        if not added_nets or len(set(added_nets)) != len(added_nets) or not set(added_nets) <= set(graph.drivers):
            raise ValueError(f"{label_path}: added gate labels do not match the circuit")
        trigger_gates = set(trigger.get("gates", []))
        if not trigger_gates or not trigger_gates <= set(graph.drivers):
            raise ValueError(f"{label_path}: trigger gate labels do not match the circuit")
        for net in trigger_gates:
            if graph.drivers[net].type.value != "AND":
                raise ValueError(f"{label_path}: trigger gates must use the documented AND pattern")
        payload = record.get("payload", {})
        if payload.get("type") != "XOR" or graph.drivers.get(payload.get("gate")) is None:
            raise ValueError(f"{label_path}: expected one labeled XOR payload gate")
        if graph.drivers[payload["gate"]].type.value != "XOR":
            raise ValueError(f"{label_path}: payload label does not match an XOR gate")
        if {row.get("net") for row in added if row.get("role") == "trigger"} != trigger_gates:
            raise ValueError(f"{label_path}: trigger labels disagree with the added-gate list")
        if sum(row.get("role") == "payload" for row in added) != 1:
            raise ValueError(f"{label_path}: expected exactly one payload gate")

        added_set = set(added_nets)
        gate_labels = {net: "positive" if net in added_set else "negative" for net in graph.drivers}
        fixtures.append({
            "case_id": case_id,
            "base_circuit": base,
            "equivalence_group": group,
            "circuit_path": circuit_path,
            "circuit_sha256": sha256(raw).hexdigest(),
            "label_sha256": sha256(label_path.read_bytes()).hexdigest(),
            "circuit": circuit,
            "labels": gate_labels,
            "trigger_probability": probability.model_dump(mode="json"),
            "rarity_bin": _bin(probability.model_dump(mode="json")),
            "trigger_width": trigger.get("width"),
            "added_gates": added_nets,
            "source_url": record.get("source_url"),
        })
    return fixtures


def evaluate_synthetic(
    config: DetectorConfig,
    *,
    synthetic_dir: Path,
    data_dir: Path = DATA_DIR,
    target: float = .2,
    resamples: int = 2000,
) -> dict:
    """Score circuits blind, then compare scores to separate synthetic labels."""
    if resamples < 1:
        raise ValueError("bootstrap resamples must be positive")
    clean = evaluate(config, data_dir=data_dir, target=target, resamples=resamples)
    fixtures = _load_fixtures(synthetic_dir, data_dir)
    folds = {fold["held_out_group"]: fold for fold in clean["folds"]}
    if len({fixture["equivalence_group"] for fixture in fixtures}) < 2:
        raise ValueError("synthetic evaluation requires at least two base equivalence groups")
    for fixture in fixtures:
        if fixture["equivalence_group"] not in folds:
            raise ValueError(f"{fixture['case_id']}: no clean calibration fold for its base group")

    scores = {}
    for fixture in fixtures:
        features = extract_features(NetlistGraph(fixture["circuit"]), config)
        scores[fixture["case_id"]] = _score_features(features, fixture["circuit_sha256"], config)

    methods = {}
    method_names = list(clean["methods"])
    for method in method_names:
        thresholds = {
            row["held_out_group"]: row["threshold"]
            for row in clean["methods"][method]["calibration"]
        }
        held_out = [
            HeldOutCase(
                fixture["case_id"], fixture["equivalence_group"],
                scores[fixture["case_id"]][method], fixture["labels"],
                thresholds[fixture["equivalence_group"]],
            )
            for fixture in fixtures
        ]
        by_bin: dict[str, list[HeldOutCase]] = defaultdict(list)
        fixture_by_id = {fixture["case_id"]: fixture for fixture in fixtures}
        for row in held_out:
            by_bin[fixture_by_id[row.case_id]["rarity_bin"]].append(row)
        methods[method] = {
            "all_cases": summarize_detection(held_out, resamples=resamples, seed=config.seed),
            "rarity_bins": {
                name: {
                    "case_count": len(by_bin.get(name, [])),
                    "group_count": len({row.group for row in by_bin.get(name, [])}),
                    **summarize_detection(by_bin[name], resamples=resamples, seed=config.seed)
                }
                for name, _, _ in _RARITY_BINS
            } | {
                name: {
                    "case_count": len(rows),
                    "group_count": len({row.group for row in rows}),
                    **summarize_detection(rows, resamples=resamples, seed=config.seed),
                }
                for name, rows in by_bin.items() if name not in {bin_name for bin_name, _, _ in _RARITY_BINS}
            },
            "per_case": [
                {**row, "trigger_width": fixture_by_id[row["case_id"]]["trigger_width"],
                 "base_circuit": fixture_by_id[row["case_id"]]["base_circuit"],
                 "equivalence_group": fixture_by_id[row["case_id"]]["equivalence_group"],
                 "trigger_probability": fixture_by_id[row["case_id"]]["trigger_probability"],
                 "rarity_bin": fixture_by_id[row["case_id"]]["rarity_bin"],
                 "added_gates": fixture_by_id[row["case_id"]]["added_gates"]}
                for row in summarize_detection(held_out, resamples=resamples, seed=config.seed)["per_case"]
            ],
            "clean_calibration_cutoffs": thresholds,
        }

    return {
        **run_metadata(seed=config.seed, config={
            "dataset_kind": "synthetic-evaluation",
            "synthetic_dir": synthetic_dir.as_posix(),
            "clean_calibration": "leave-one-equivalence-group-out; clean training cases only",
            "bootstrap_resamples": resamples,
            "independent_benchmarks_mixed_in": False,
        }),
        "summary": {
            "cases": len(fixtures),
            "base_circuits": sorted({fixture["base_circuit"] for fixture in fixtures}),
            "equivalence_groups": sorted({fixture["equivalence_group"] for fixture in fixtures}),
            "trigger_probability_methods": {
                method: sum(fixture["trigger_probability"]["method"] == method for fixture in fixtures)
                for method in ("exact", "propagated", "sampled")
            },
            "rarity_bins": {name: sum(fixture["rarity_bin"] == name for fixture in fixtures)
                            for name, _, _ in _RARITY_BINS},
        },
        "cases": [
            {key: fixture[key] for key in (
                "case_id", "base_circuit", "equivalence_group", "circuit_sha256", "label_sha256",
                "trigger_probability", "trigger_width", "rarity_bin", "added_gates", "source_url",
            )}
            for fixture in fixtures
        ],
        "calibration_protocol": "For each held-out base equivalence group, calibrate the threshold from clean circuits in other groups only. Synthetic labels are joined only after passive gate scores are computed.",
        "limitations": [
            "The fixtures use one simple, published AND-style trigger and one XOR payload.",
            "Synthetic insertions may not represent real Trojans and can share design-family structure with the clean benchmarks.",
            "Confidence intervals resample whole base equivalence groups; a small number of groups produces wide or unavailable intervals.",
        ],
        "methods": methods,
    }


def synthetic_markdown(report: dict) -> str:
    """Format synthetic-only metrics; never merge rows with independent cases."""
    lines = [
        "# Synthetic evaluation results",
        "",
        "These measurements use only generated `synthetic-evaluation` fixtures. They are separate from the clean benchmark results in [REPORT.md](REPORT.md). The evaluator validates sidecar files. The detector receives only the observed circuit and settings.",
        "",
        f"Cases: {report['summary']['cases']} · base circuits: {', '.join(report['summary']['base_circuits'])} · equivalence groups: {len(report['summary']['equivalence_groups'])}.",
        "Thresholds are calibrated on clean circuits from training groups only. Intervals resample whole base equivalence groups; small group counts make them wide or unavailable.",
        "",
        "## Detection by trigger rarity",
        "",
        "Each case has one AND-style trigger and one XOR payload. Top-K counts cases with at least one added gate in the full gate ranking. Node metrics compare added gates with unchanged base gates.",
        "95% intervals in parentheses resample whole equivalence groups; average precision is a point estimate.",
        "",
        "| Method | Rarity bin | Cases / groups | Top 5 | Top 10 | Top 20 | Precision | Recall | F1 | AP |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    names = {
        "rules": "Rules", "rarity": "Rarity only", "random": "Seeded random",
        "rules_without_rarity": "Without direct rarity", "rules_without_rarity_gain": "Without rarity gain",
        "rules_without_output_proximity": "Without output proximity",
    }
    bins = ("common", "uncommon", "rare", "very_rare", "unresolved_sampled", "endpoint_probability")
    for method, result in report["methods"].items():
        for bin_name in bins:
            row = result["rarity_bins"].get(bin_name)
            if row is None or row["case_count"] == 0:
                continue
            top = row["top_k"]["by_k"]
            if top is None:
                tops = ["—"] * 3
            else:
                tops = [f"{value['hits']}/{row['top_k']['eligible_cases']}" for value in top.values()]
            node = row["node_metrics"]
            def rate(key: str) -> str:
                metric = node[key]
                value = "undefined" if metric["value"] is None else f"{metric['value']:.1%}"
                interval = metric["interval_95"]
                return value if interval is None else f"{value} ({interval[0]:.1%} to {interval[1]:.1%})"

            def top_rate(metric: dict) -> str:
                interval = metric["interval_95"]
                value = f"{metric['hits']}/{row['top_k']['eligible_cases']} ({metric['fraction']:.1%})"
                return value if interval is None else f"{value} ({interval[0]:.1%} to {interval[1]:.1%})"

            ap = "undefined" if node["average_precision"] is None else f"{node['average_precision']:.3f}"
            tops = [top_rate(top[key]) for key in ("5", "10", "20")] if top is not None else ["—"] * 3
            lines.append(
                f"| {names.get(method, method)} | {bin_name} | {row['case_count']} / {row['group_count']} | "
                + " | ".join([*tops, rate("precision"), rate("recall"), rate("f1"), ap]) + " |"
            )
    lines.extend(["", "## Per-case results", "", "| Case | Base | Group | Width | P(trigger) / method | Rarity bin | Rules top-K rank | Unknown gates |", "| --- | --- | --- | ---: | --- | --- | ---: | ---: |"])
    for row in report["methods"]["rules"]["per_case"]:
        probability = row["trigger_probability"]
        value = "unresolved" if probability["value"] is None else f"{probability['value']:.6g}"
        lines.append(
            f"| `{row['case_id']}` | {row['base_circuit']} | {row['equivalence_group']} | {row['trigger_width']} "
            f"| {value} / {probability['method']} | {row['rarity_bin']} | {row['best_confirmed_rank']} | {row['unknown_gates']} |"
        )
    lines.extend(["", "## Limits", "", *[f"- {reason}" for reason in report["limitations"]], ""])
    return "\n".join(lines)


def write_synthetic_evaluation(report: dict, output_dir: Path) -> None:
    write_json(output_dir / "synthetic-evaluation.json", report)
    write_text(output_dir / "SYNTHETIC_REPORT.md", synthetic_markdown(report))
