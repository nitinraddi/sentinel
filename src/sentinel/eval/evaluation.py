"""Run clean held-out evaluation using fixed passive gate rankings."""

from collections.abc import Mapping
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path
from typing import Literal

from sentinel.benchmarks import DATA_DIR
from sentinel.detect.features import extract_features
from sentinel.detect.ranking import RankingInputs, score_contributions, total_score
from sentinel.netlist import NetlistGraph, parse_bench, parse_structural_verilog
from sentinel.runs import run_metadata
from sentinel.schemas import DetectorConfig, ReviewAnnotation

from .dataset import load_dataset
from .detection_metrics import TOP_K, HeldOutCase, summarize_detection
from .external_data import Label
from .metrics import CleanCircuitResult, alarm_threshold, summarize_clean

_SMOKE_GROUPS = {"c17", "c432", "c499-c1355"}
_RULE_TERMS = ("rarity", "rarity_gain", "output_proximity")


def _checked_bytes(path: str, expected: str) -> bytes:
    contents = Path(path).read_bytes()
    if sha256(contents).hexdigest() != expected:
        raise ValueError(f"{path}: changed since dataset validation")
    return contents


def _score_circuit(name: str, case: dict, config: DetectorConfig) -> dict[str, dict[str, float]]:
    contents = _checked_bytes(case["circuit_path"], case["sha256"])
    suffix = Path(case["circuit_path"]).suffix.lower()
    if suffix == ".v":
        circuit = parse_structural_verilog(contents.decode("utf-8-sig"), name=name)
    else:
        circuit = parse_bench(contents.decode("utf-8-sig"), name=name)
    features = extract_features(NetlistGraph(circuit), config)
    return _score_features(features, case["sha256"], config)


def _score_features(
    features: Mapping[str, RankingInputs], fingerprint: str, config: DetectorConfig,
) -> dict[str, dict[str, float]]:
    rules = score_contributions(features, config, "rules")
    rarity = score_contributions(features, config, "rarity")
    seed_material = sha256(f"{config.seed}:{fingerprint}".encode()).digest()
    random_config = config.model_copy(update={"seed": int.from_bytes(seed_material, "big")})
    random = score_contributions(features, random_config, "random")
    scores = {
        "rules": {net: total_score(parts) for net, parts in rules.items()},
        "rarity": {net: total_score(parts) for net, parts in rarity.items()},
        "random": {net: total_score(parts) for net, parts in random.items()},
    }
    for omitted in _RULE_TERMS:
        scores[f"rules_without_{omitted}"] = {
            net: total_score({name: value for name, value in parts.items() if name != omitted})
            for net, parts in rules.items()
        }
    return scores


def _review_hits(scores: dict[str, float], review: ReviewAnnotation) -> dict[str, bool]:
    ranked = sorted(scores, key=lambda net: (-scores[net], net))[:max(TOP_K)]
    reviewed = set(review.flagged_gates)
    return {str(k): bool(reviewed.intersection(ranked[:k])) for k in TOP_K}


def _evaluate_method(
    name: str, cases: dict, folds: list[dict], scores: dict[str, dict[str, float]],
    annotations: dict[str, ReviewAnnotation], *, score_ceiling: float, target: float, resamples: int, seed: int,
    external_labels: dict[str, dict[str, Label]] | None = None,
) -> dict:
    clean_results = []
    calibration = []
    reviewed_hits = {}
    external_results = []
    for fold in folds:
        training_group_maxima: dict[str, float] = {}
        for case_id in fold["train"]:
            case = cases[case_id]
            if case["classification"] == "clean_benchmark":
                group = case["equivalence_group"]
                observed_max = max(scores[case_id].values(), default=0.0)
                training_group_maxima[group] = max(training_group_maxima.get(group, 0.0), observed_max)
        threshold = alarm_threshold(list(training_group_maxima.values()), target)
        held_out = fold["held_out_group"]
        calibration.append({
            "held_out_group": held_out,
            "threshold": threshold,
            "training_group_maxima": training_group_maxima,
        })
        for case_id in fold["test"]:
            gate_scores = scores[case_id]
            if case_id in annotations:
                reviewed_hits[case_id] = _review_hits(gate_scores, annotations[case_id])
            elif external_labels is not None and case_id in external_labels:
                external_results.append(HeldOutCase(case_id, held_out, gate_scores, external_labels[case_id], threshold))
            else:
                clean_results.append(CleanCircuitResult(
                    case_id, held_out, threshold, len(gate_scores),
                    sum(score > threshold for score in gate_scores.values()),
                    sum(score == threshold for score in gate_scores.values()),
                    threshold >= score_ceiling,
                ))
    omissions = name.removeprefix("rules_without_") if name.startswith("rules_without_") else None
    result = {
        "omitted_rule_term": omissions,
        "score_ceiling": score_ceiling,
        "clean_summary": summarize_clean(clean_results, resamples=resamples, seed=seed),
        "circuits_at_score_ceiling": sum(row.threshold_at_score_ceiling for row in clean_results),
        "clean_circuits": [asdict(row) for row in clean_results],
        "calibration": calibration,
        "reviewed_overlap": {
            "status": "measured" if reviewed_hits else "not run",
            "circuits": len(reviewed_hits),
            "top_k_hits": {str(k): sum(row[str(k)] for row in reviewed_hits.values()) for k in TOP_K} if reviewed_hits else None,
            "per_circuit": reviewed_hits,
        },
    }
    if external_results:
        result["external_detection"] = summarize_detection(external_results, resamples=resamples, seed=seed)
    return result


def evaluate(
    config: DetectorConfig, *, data_dir: Path = DATA_DIR, review_dir: Path | None = None,
    external_dir: Path | None = None, netlist_dir: Path | None = None,
    scope: Literal["all", "smoke"] = "all", target: float = .2, resamples: int = 2000,
) -> dict:
    """Evaluate alarms and optional review overlap without fitting a detector."""
    if scope not in ("all", "smoke"):
        raise ValueError(f"unknown evaluation scope {scope!r}")
    if resamples < 1:
        raise ValueError("bootstrap resamples must be positive")
    if not 0 <= target < 1:
        raise ValueError("training alarm target must be in [0, 1)")

    manifest, external, netlist_labels = load_dataset(data_dir, review_dir, external_dir, netlist_dir)
    cases = {
        name: case for name, case in manifest["cases"].items()
        if scope == "all" or case["equivalence_group"] in _SMOKE_GROUPS
    }
    if external is not None and not (external.cases.keys() & cases.keys()):
        raise ValueError("the smoke subset includes no supplied external groups. Run eval --all instead.")
    folds = [
        {**fold, "train": [name for name in fold["train"] if name in cases]}
        for fold in manifest["folds"] if any(name in cases for name in fold["test"])
    ]
    if len(folds) < 2:
        raise ValueError("evaluation requires at least two clean equivalence groups in scope")

    annotations = {
        name: ReviewAnnotation.model_validate_json(_checked_bytes(case["review_path"], case["review_sha256"]))
        for name, case in cases.items() if case["classification"] == "reviewed"
    }
    per_circuit = {}
    for name, case in cases.items():
        if external is not None and name in external.gates:
            per_circuit[name] = _score_features(external.gates[name], case["feature_sha256"], config)
        else:
            per_circuit[name] = _score_circuit(name, case, config)
    weights = config.weights.model_dump()
    ceilings = {"rules": total_score(weights), "rarity": 1.0, "random": 1.0}
    ceilings.update({
        f"rules_without_{omitted}": total_score({name: value for name, value in weights.items() if name != omitted})
        for omitted in _RULE_TERMS
    })
    labels_for_eval = dict(external.labels) if external is not None else {}
    labels_for_eval.update(netlist_labels)
    methods = {
        method: _evaluate_method(
            method, cases, folds, {name: scores[method] for name, scores in per_circuit.items()}, annotations,
            score_ceiling=ceiling, target=target, resamples=resamples, seed=config.seed,
            external_labels=labels_for_eval or None,
        )
        for method, ceiling in ceilings.items()
    }
    not_run = {
        "node_precision_recall_f1_ap": "Requires adjudicated positive cases and gate labels.",
        "trojan_top_k": "Requires independent confirmed-positive circuits.",
        "pr_curves": "No gate-level precision–recall curve was generated.",
        "trigger_family_holdouts_and_stealth_curve": "Requires confirmed cases with family and probability annotations.",
        "supervised_baselines": "Random Forest and logistic regression require suitable training labels and enough independent groups.",
        "generator_bias": "Synthetic variants are reported separately; one simple insertion pattern cannot characterize or rule out generator bias.",
    }
    measured = methods["rules"].get("external_detection")
    if measured and measured["status"] == "measured":
        del not_run["trojan_top_k"]
        if measured["node_metrics"]["average_precision"] is None:
            not_run["node_precision_recall_f1_ap"] = "Recall is reported for confirmed positives. Precision, F1, and AP require confirmed negatives."
        else:
            del not_run["node_precision_recall_f1_ap"]
    if not measured:
        not_run["external_benchmarks"] = "No independently annotated external gate features were evaluated."
    report = {
        **run_metadata(seed=config.seed, config={
            "scope": scope, "dataset": manifest["config"], "detector": config.model_dump(),
            "training_group_alarm_target": target, "bootstrap_resamples": resamples,
            "review_top_k": list(TOP_K), "random_seed": "SHA-256 of seed and circuit or feature checksum",
        }),
        "cases": cases,
        "folds": folds,
        "methods": methods,
        "not_run": not_run,
    }
    if external is not None:
        report["external_input_sha256"] = external.input_sha256
    if "annotation_input_sha256" in manifest:
        report["annotation_input_sha256"] = manifest["annotation_input_sha256"]
    return report
