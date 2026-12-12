"""Compare frozen ranking variants. Only this evaluation sees paired circuits."""
from pathlib import Path

from sentinel.detect import model_config as cfg
from sentinel.detect.features import extract_features
from sentinel.detect.timing import region_timing
from sentinel.detect.power import UNITS, totals
from sentinel.detect.ranking import rank_graph
from sentinel.netlist import NetlistGraph, load_bench
from sentinel.runs import run_metadata, write_json, write_text
from sentinel.benchmarks import DATA_DIR
from sentinel.synthetic import DEFAULT_OUTPUT_DIR
from .dataset import build_dataset
from .detection_metrics import HeldOutCase, summarize_detection
from .evaluation import _evaluate_method, _score_features
from .synthetic_evaluation import _load_fixtures


def variants(circuit, checksum, config):
    graph = NetlistGraph(circuit)
    features = extract_features(graph, config)
    result = rank_graph(graph, features, config)
    scores = _score_features(features, checksum, config)
    power = result.power
    terms = {}
    for n, gate in power["gates"].items():
        # Use the original shortlist components. Other gates form singletons.
        region = power["regions"][gate["region"]] if "region" in gate else totals(power["gates"], [n], power["circuit"])
        terms[n] = {"share": region["total_share"], "dormant": float(gate["dormant"]),
                    "power_outlier": min(1., gate["outlier"] / cfg.OUTLIER_Z)}
    add_variants(scores, terms, "power")
    for n, values in terms.items():
        row = result.timing["nets"][n]
        index = power["gates"][n].get("region")
        if index is None:
            peer = result.timing["peer_delays"][features[n].gate_type.value]
            unusual = (row["slack"] is not None and cfg.PEER_MULTIPLE * peer <= row["delay"]
                       <= cfg.SMALL_FRACTION * result.timing["critical_delay"])
        else:
            unusual = result.timing["regions"][index]["unusual_delay"]
        values.update(rare_output=float(row["rare_at_output"]), region_delay=float(unusual),
                      slack_outlier=float(row["outlier"]))
    add_variants(scores, terms, "combined")
    return scores, result


def add_variants(scores, terms, name):
    for omit in [None, *next(iter(terms.values()))]:
        key = f"{name}_without_{omit}" if omit else name
        scores[key] = {}
        for n, values in terms.items():
            active = [v for k, v in values.items() if k != omit]
            scores[key][n] = (scores["rules"][n] + cfg.TERM_WEIGHT * sum(active)) / (1 + cfg.TERM_WEIGHT * len(active))


def comparison(fixture, observed, clean):
    base = clean[fixture["base_circuit"]]
    delta = {k: observed.power["circuit"][k] - v for k, v in base.power["circuit"].items()}
    planted = totals(observed.power["gates"], fixture["added_gates"])
    regions = [r["total"] for record in clean.values() for r in record.power["regions"]]
    spread = max(regions) - min(regions)
    row = {"case": fixture["case_id"], "power_delta": delta, "planted_power": planted,
           "clean_power_range": spread, "exceeds_power_range": delta["total"] > spread,
           "planted_exceeds_power_range": planted["total"] > spread}
    timing, original = observed.timing, base.timing
    graph = NetlistGraph(fixture["circuit"])
    affected = set().union(*(graph.descendants(n) for n in fixture["added_gates"]))
    planted = region_timing(graph, fixture["added_gates"], timing["nets"],
                            timing["critical_delay"], timing["peer_delays"])
    clean_delays = [r["added_delay"] for c in clean.values() for r in c.timing["regions"]]
    delay_range = max(clean_delays) - min(clean_delays)
    row.update({
        "critical_change": timing["critical_delay"] - original["critical_delay"],
        "output_changes": {n: timing["nets"][n]["arrival"] - original["nets"][n]["arrival"]
                           for n in graph.circuit.outputs if n in affected},
        "planted_delay": planted["added_delay"], "clean_delay_range": delay_range,
        "exceeds_delay_range": planted["added_delay"] > delay_range,
    })
    return row


def evaluate_layers(config, output=Path("results"), resamples=2000):
    manifest = build_dataset()
    cases, folds = manifest["cases"], manifest["folds"]
    scores, clean, observed = {}, {}, {}
    for name, case in cases.items():
        scores[name], clean[name] = variants(load_bench(Path(case["circuit_path"])), case["sha256"], config)
    fixtures = _load_fixtures(DEFAULT_OUTPUT_DIR, DATA_DIR)
    if len({f["equivalence_group"] for f in fixtures}) < 2:
        raise ValueError("at least two fixture groups required")
    for f in fixtures:
        name = f["case_id"]
        scores[name], observed[name] = variants(f["circuit"], f["circuit_sha256"], config)
    methods = {}
    for method in next(iter(scores.values())):
        if method.startswith("rules_without_"):
            continue
        clean_result = _evaluate_method(
            method, cases, folds, {n: scores[n][method] for n in clean}, {},
            score_ceiling=1., target=.2, resamples=resamples, seed=config.seed,
        )
        cutoffs = {r["held_out_group"]: r["threshold"] for r in clean_result["calibration"]}
        held = [HeldOutCase(f["case_id"], f["equivalence_group"], scores[f["case_id"]][method],
                            f["labels"], cutoffs[f["equivalence_group"]]) for f in fixtures]
        methods[method] = {"clean": clean_result,
                           "synthetic": summarize_detection(held, resamples=resamples, seed=config.seed)}
    report = run_metadata(seed=config.seed, config={"detector": config.model_dump(), "term_weight": cfg.TERM_WEIGHT,
                                                  "resamples": resamples, "training_alarm_target": .2})
    report["config"]["model_assumptions"] = {k: v for k, v in vars(cfg).items() if k.isupper()}
    report.update({"methods": methods, "power_units": UNITS, "independent_cases": 0,
                   "comparison_label": "ground-truth comparison (evaluation mode only)",
                   "comparison": [comparison(f, observed[f["case_id"]], clean) for f in fixtures],
                   "toggle_disagreements": {n: r.power["disagreements"] for n, r in {**clean, **observed}.items()}})
    write_json(output / "layers.json", report)
    markdown = render(report)
    write_text(output / "LAYERS.md", markdown)
    print(markdown)


def render(report):
    lines = ["# Model comparison", "", "No independent Trojan benchmark has been evaluated.",
             "Top-K and pooled average precision use synthetic fixtures only. These are not independent cases.",
             "See [JSON](layers.json) for group intervals, thresholds, misses and toggle disagreements.", "",
             "| Ranking | Clean alarms | Top 5 | Top 10 | Top 20 | AP |", "|---|---:|---:|---:|---:|---:|"]
    for method, row in report["methods"].items():
        clean = row["clean"]["clean_summary"]
        top = row["synthetic"]["top_k"]
        hits = " | ".join(f"{v['hits']}/{top['eligible_cases']}" for v in top["by_k"].values())
        ap = row["synthetic"]["node_metrics"]["average_precision"]
        lines.append(f"| {method} | {clean['alarmed_circuits']}/{clean['circuits']} | {hits} | {ap:.5f} |")
    baseline = report["methods"]["rules"]["synthetic"]
    for name in ("power", "combined"):
        current = report["methods"][name]["synthetic"]
        change = current["node_metrics"]["average_precision"] - baseline["node_metrics"]["average_precision"]
        hits = current["top_k"]["by_k"]["10"]["hits"] - baseline["top_k"]["by_k"]["10"]["hits"]
        lines += ["", f"Compared with rules, {name} changed top-10 hits by {hits:+d} and AP by {change:+.5f}."]
    lines += ["", "Small fixture counts limit inference. There is no independent evidence of improvement."]
    lines += ["", "## " + report["comparison_label"], "", report["power_units"], "",
              "| Fixture | Dynamic change | Leakage change | Total change | Planted total | Clean region range | change above range? |",
              "|---|---:|---:|---:|---:|---:|---|"]
    for r in report["comparison"]:
        d = r["power_delta"]
        lines.append(f"| {r['case']} | {d['dynamic']:.3f} | {d['leakage']:.3f} | {d['total']:.3f} | "
                     f"{r['planted_power']['total']:.3f} | {r['clean_power_range']:.3f} | {r['exceeds_power_range']} |")
    lines += ["", "Relative timing estimates", "",
              "| Fixture | Critical change | Output arrival changes | Planted delay | Clean delay range | Planted above range? |",
              "|---|---:|---|---:|---:|---|"]
    for r in report["comparison"]:
        changes = ", ".join(f"{n} {v:+.2f}" for n, v in r["output_changes"].items())
        lines.append(f"| {r['case']} | {r['critical_change']:.2f} | {changes} | {r['planted_delay']:.2f} | "
                     f"{r['clean_delay_range']:.2f} | {r['exceeds_delay_range']} |")
    return "\n".join(lines) + "\n"
