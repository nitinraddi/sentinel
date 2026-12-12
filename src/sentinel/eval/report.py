"""Render the clean evaluation and baselines from their recorded measurements."""

from io import StringIO
from pathlib import Path

from sentinel.runs import write_json, write_text

_TITLES = {
    "rules": "Rules", "rarity": "Rarity only", "random": "Seeded random",
    "rules_without_rarity": "Rules without direct rarity", "rules_without_rarity_gain": "Rules without rarity gain",
    "rules_without_output_proximity": "Rules without output proximity",
}


def _percent(value: float) -> str:
    return f"{value:.1%}"


def _rate_with_interval(rate: dict) -> str:
    if rate["value"] is None:
        return "Undefined"
    value = _percent(rate["value"])
    if rate["interval_95"] is None:
        return value
    low, high = rate["interval_95"]
    return f"{value} ({_percent(low)} to {_percent(high)})"


def _external_markdown(methods: dict) -> list[str]:
    rules = methods["rules"].get("external_detection")
    if rules is None:
        return []
    lines = ["", "## Independent gate-level detection", ""]
    top_k = rules["top_k"]
    if top_k["by_k"] is None:
        return [*lines, "Not run. The supplied external cases contain no independently confirmed positive gates."]
    node = rules["node_metrics"]
    lines.extend([
        f"Eligible cases: {top_k['eligible_cases']} across {top_k['eligible_groups']} groups. "
        f"Node metrics use {node['adjudicated_gates']} adjudicated gates and exclude {node['unknown_gates_excluded']} unknown gates.",
        "The top-K ranking includes all measured gates. Parenthesized intervals resample whole equivalence groups. "
        "The clean-alarm table above uses the same method-specific clean-only calibration protocol.",
        "", "| Method | " + " | ".join(f"Top {k}" for k in top_k["by_k"]) + " |",
        "| --- | " + " | ".join("---:" for _ in top_k["by_k"]) + " |",
    ])
    for method, result in methods.items():
        metrics = result["external_detection"]["top_k"]
        cells = [
            f"{row['hits']}/{metrics['eligible_cases']} " + _rate_with_interval({"value": row["fraction"], "interval_95": row["interval_95"]})
            for row in metrics["by_k"].values()
        ]
        lines.append(f"| {_TITLES[method]} | " + " | ".join(cells) + " |")
    lines.extend([
        "", "| Method | Precision | Recall | F1 | Average precision |", "| --- | ---: | ---: | ---: | ---: |",
    ])
    for method, result in methods.items():
        metrics = result["external_detection"]["node_metrics"]
        cells = [_rate_with_interval(metrics[name]) for name in ("precision", "recall", "f1")]
        ap = metrics["average_precision"]
        lines.append(f"| {_TITLES[method]} | " + " | ".join([*cells, "Undefined" if ap is None else _percent(ap)]) + " |")
    lines.extend(["", "### Rule misses and cutoff effects", ""])
    least_k = int(next(iter(top_k["by_k"])))
    misses = [row for row in rules["per_case"] if row["best_confirmed_rank"] is not None and (
        row["best_confirmed_rank"] > least_k or row["confirmed_positives_at_or_below_cutoff"]
    )]
    if not misses:
        lines.append("Every eligible case had a confirmed gate in the shortest shortlist. All adjudicated positives exceeded their cutoff.")
    for case in misses:
        lines.append(f"- `{case['case_id']}`. First confirmed gate at rank {case['best_confirmed_rank']}. "
                     f"{case['confirmed_positives_at_or_below_cutoff']} of {case['confirmed_positive_gates']} confirmed gates were at or below the cutoff.")
    return lines


def _netlist_provenance(cases: dict) -> list[str]:
    direct = [(case_id, case) for case_id, case in cases.items() if case.get("classification") == "external_netlist"]
    if not direct:
        return []
    lines = [
        "", "### Source netlists and label provenance", "",
        "Features were computed by SENTINEL from each original gate-level file. Labels were loaded separately after scoring; unlisted gates remain unknown. "
        "The supplied case metadata does not provide family labels, so seen-family versus unseen-family results are not available.",
        "", "| Case | Base / group | Format / gates | Version | SHA-256 | Trigger / payload | Published description | Usage terms | Source |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for case_id, case in direct:
        clean = lambda value: str(value or "not stated").replace("|", "\\|").replace("\n", " ")
        lines.append(
            f"| `{case_id}` | {clean(case['base_circuit'])} / {clean(case['equivalence_group'])} "
            f"| {clean(case['netlist_format'])} / {case['gate_count']} | {clean(case['version'])} "
            f"| `{case['source_sha256']}` | {clean(case['trigger_type'])} / {clean(case['payload_type'])} "
            f"| {clean(case['published_description'])} | {clean(case['usage_terms'])} "
            f"| [source]({case['source_url']}) |"
        )
    return lines


def _markdown(report: dict) -> str:
    settings = report["config"]
    methods = report["methods"]
    lines = [
        "# SENTINEL evaluation",
        "",
        f"The training-group alarm target was {_percent(settings['training_group_alarm_target'])}.",
        "Each threshold was recalibrated with the held-out group excluded. The intervals resample whole held-out groups.",
        "",
        "[Source measurements](evaluation.json) · [Clean alarm chart](clean-false-alarms.svg)",
        "",
        "## Clean benchmarks",
        "",
        "| Method | Alarmed clean circuits | Circuit alarm fraction (95% interval) | Mean flagged gates per circuit (95% interval) | Circuits with cutoff at score ceiling |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for name, result in methods.items():
        summary = result["clean_summary"]
        low, high = summary["alarm_fraction_95ci"]
        mean_low, mean_high = summary["mean_flags_per_circuit_95ci"]
        lines.append(
            f"| {_TITLES[name]} | {summary['alarmed_circuits']}/{summary['circuits']} "
            f"| {_percent(summary['alarm_fraction'])} ({_percent(low)} to {_percent(high)}) "
            f"| {summary['mean_flags_per_circuit']:.2f} ({mean_low:.2f} to {mean_high:.2f}) "
            f"| {result['circuits_at_score_ceiling']} |"
        )
    lines.extend([
        "", "## Rules on each clean circuit", "",
        "An alarm requires a score strictly greater than the cutoff. A cutoff at the score ceiling disables alarms for that fold.",
        "", "| Circuit | Held-out group | Gate score cutoff | Flagged gates | Gates tied at cutoff | Gates scored |",
        "| --- | --- | ---: | ---: | ---: | ---: |",
    ])
    for row in methods["rules"]["clean_circuits"]:
        lines.append(
            f"| {row['circuit_id']} | {row['equivalence_group']} | {row['threshold']:.6f} "
            f"| {row['flagged_gates']} | {row['gates_tied_at_threshold']} | {row['gates_scored']} |"
        )

    lines.extend(["", "## Independent review overlap", ""])
    hits = methods["rules"]["reviewed_overlap"]
    if hits["status"] == "not run":
        lines.append("Not run. This evaluation contains no independently reviewed circuits.")
    else:
        lines.append("A hit means the shortlist includes a gate identified by an independent reviewer.")
        lines.append("")
        lines.append("| Method | " + " | ".join(f"Top {k}" for k in hits["top_k_hits"]) + " |")
        lines.append("| --- | " + " | ".join("---:" for _ in hits["top_k_hits"]) + " |")
        for name, result in methods.items():
            overlap = result["reviewed_overlap"]
            counts = " | ".join(f"{count}/{overlap['circuits']}" for count in overlap["top_k_hits"].values())
            lines.append(f"| {_TITLES[name]} | {counts} |")

    lines.extend(_external_markdown(methods))
    lines.extend(_netlist_provenance(report["cases"]))
    lines.extend(["", "See [project status](../docs/STATUS.md) and the separate [power and timing comparison](LAYERS.md) on synthetic fixtures.", "", "## Not run", ""])
    for metric, reason in report["not_run"].items():
        lines.append(f"- **{metric.replace('_', ' ').capitalize()}.** {reason}")
    lines.extend(["", "See [evaluation methods and limitations](../docs/EVALUATION.md).", ""])
    return "\n".join(lines)


def _figure(report: dict) -> str:
    try:
        from matplotlib import rc_context
        from matplotlib.figure import Figure
        from matplotlib.ticker import PercentFormatter
    except ModuleNotFoundError as exc:
        raise ValueError('install the evaluation chart dependency with python -m pip install -e ".[eval]"') from exc

    methods = report["methods"]
    rules = methods["rules"]["clean_circuits"]
    with rc_context({"svg.hashsalt": "sentinel-clean-alarms", "svg.fonttype": "none", "font.family": "DejaVu Sans"}):
        figure = Figure(figsize=(10.6, 5.3), layout="constrained", facecolor="white")
        rates, counts = figure.subplots(ncols=2)
        figure.suptitle("Clean benchmark alarms in held-out groups", fontsize=16, fontweight="bold")
        for index, result in enumerate(methods.values()):
            summary = result["clean_summary"]
            low, high = summary["alarm_fraction_95ci"]
            rates.hlines(index, low, high, color="#1C6382", linewidth=2)
            rates.scatter(summary["alarm_fraction"], index, color="#1C6382", zorder=3)
        rates.set_yticks(range(len(methods)), [_TITLES[name] for name in methods])
        rates.set_xlim(-.025, 1.025)
        rates.xaxis.set_major_formatter(PercentFormatter(xmax=1))
        rates.set_xlabel("Clean circuits with an alarm (95% interval)")
        rates.invert_yaxis()
        counts.barh([row["circuit_id"] for row in rules], [row["flagged_gates"] for row in rules], color="#1C6382")
        counts.set_xlabel("Gates flagged by the rule detector")
        counts.invert_yaxis()
        for axes in (rates, counts):
            axes.spines[["top", "right", "left"]].set_visible(False)
            axes.grid(axis="x", alpha=.25)
            axes.set_axisbelow(True)
        buffer = StringIO()
        figure.savefig(buffer, format="svg", metadata={"Date": None, "Title": "Held-out clean benchmark alarms"})
    return "\n".join(line.rstrip() for line in buffer.getvalue().splitlines()) + "\n"


def write_evaluation(output_dir: Path, report: dict) -> None:
    """Generate matching JSON, Markdown, and a reproducible static figure."""
    markdown = _markdown(report)
    figure = _figure(report)
    write_json(output_dir / "evaluation.json", report)
    write_text(output_dir / "REPORT.md", markdown)
    write_text(output_dir / "clean-false-alarms.svg", figure)
