"""Run SENTINEL from a terminal."""

import argparse
from hashlib import sha256
from importlib.resources import files
from pathlib import Path
from time import perf_counter

from .benchmarks import DATA_DIR, circuit_path, write_audit
from .demo import cache_demo, write_static_report
from .detect import analyse
from .eval.dataset import build_dataset
from .eval.evaluation import evaluate
from .eval.report import write_evaluation
from .eval.scalability import profile_suite, write_profile
from .eval.synthetic_evaluation import evaluate_synthetic, write_synthetic_evaluation
from .netlist import NetlistGraph, load_bench, parse_bench
from .runs import run_metadata, write_json
from .schemas import (
    Circuit, DetectionResult, DetectorConfig, Probability, ReviewAnnotation, VectorSuite, VerificationEvidence,
)
from .synthetic import DEFAULT_OUTPUT_DIR, build_synthetic_case
from .sim import exact_probabilities, propagated_probabilities, sampled_probabilities
from .sim.probability import DEFAULT_SEED, MAX_EXACT_INPUTS
from .verify import parse_vector_suite, verify_vectors


def export_schemas(output_dir: Path) -> None:
    """Export JSON contracts from the same models used at runtime."""
    write_json(output_dir / "circuit.schema.json", Circuit.model_json_schema())
    write_json(output_dir / "probability.schema.json", Probability.model_json_schema())
    write_json(output_dir / "review-annotation.schema.json", ReviewAnnotation.model_json_schema())
    write_json(output_dir / "detection.schema.json", DetectionResult.model_json_schema())
    write_json(output_dir / "detector-config.schema.json", DetectorConfig.model_json_schema())
    write_json(output_dir / "vector-suite.schema.json", VectorSuite.model_json_schema())
    write_json(output_dir / "evidence.schema.json", VerificationEvidence.model_json_schema())


def load_detector_config(path: Path | None) -> DetectorConfig:
    """Load user-selected settings or the packaged detector defaults."""
    source = path or files("sentinel").joinpath("detector_defaults.json")
    return DetectorConfig.model_validate_json(source.read_text(encoding="utf-8"))


def run_analysis(args: argparse.Namespace) -> None:
    """Run a passive ranking and optionally record it as JSON."""
    config = load_detector_config(args.config)
    if args.top is not None:
        config = DetectorConfig.model_validate({**config.model_dump(), "top_k": args.top})
    circuit = load_bench(circuit_path(args.circuit))
    result = analyse(circuit, config, method=args.method)
    print(f"{result.circuit_id}: showing {len(result.flagged)} of {result.gates_examined} gates ({args.method} ranking)")
    for gate in result.flagged:
        print(f"{gate.net}\t{gate.score:.4f}\t{' '.join(gate.reasons)}")
    if args.output is not None:
        settings = {"method": args.method, **config.model_dump()}
        report = run_metadata(seed=config.seed, config=settings)
        report["detection"] = result.model_dump(mode="json")
        write_json(args.output, report)


def run_dataset(args: argparse.Namespace) -> None:
    """Validate the entire corpus before writing the grouped manifest."""
    report = build_dataset(args.data_dir, args.review_dir, args.external_dir, args.netlist_dir)
    write_json(args.output, report)
    summary = report["summary"]
    print(
        f"Validated {summary['clean_benchmarks']} clean benchmarks and {summary['reviewed_circuits']} reviewed circuits "
        f"in {summary['groups']} evaluation groups. Wrote {args.output}."
    )
    if "external_feature_circuits" in summary:
        print(f"Included {summary['external_feature_circuits']} external cases with passive gate measurements.")
    if summary.get("external_netlists"):
        print(f"Parsed {summary['external_netlists']} external gate-level netlists and computed their features locally.")


def run_evaluation(args: argparse.Namespace) -> None:
    """Evaluate the fixed rankings and publish the measured artifacts."""
    report = evaluate(
        load_detector_config(args.config), data_dir=args.data_dir, review_dir=args.review_dir, scope=args.scope,
        external_dir=args.external_dir, netlist_dir=args.netlist_dir, target=args.alarm_target, resamples=args.bootstrap,
    )
    write_evaluation(args.output_dir, report)
    print(f"Evaluated {len(report['cases'])} circuits in {len(report['folds'])} folds. Wrote {args.output_dir / 'REPORT.md'}.")


def run_profile(args: argparse.Namespace) -> None:
    """Measure the clean suite and publish the timings and chart."""
    report = profile_suite(
        load_detector_config(args.config), data_dir=args.data_dir, circuit_names=tuple(args.circuit),
        vector_count=args.vectors, repeats=args.repeats,
    )
    write_profile(args.output_dir, report)
    print(f"Measured {len(report['circuits'])} clean circuits. Wrote {args.output_dir / 'scalability.json'}.")


def run_synthetic_build(args: argparse.Namespace) -> None:
    """Create one labeled synthetic-only evaluation fixture."""
    result = build_synthetic_case(
        args.base_circuit,
        seed=args.seed,
        trigger_width=args.trigger_width,
        data_dir=args.data_dir,
        output_dir=args.output_dir,
        probability_method=args.probability_method,
        probability_samples=args.probability_samples,
        verification_vectors=args.verification_vectors,
    )
    probability = result["record"]["trigger"]["probability"]
    value = probability["value"]
    rendered = f"{value:.8g}" if value is not None else f"unobserved at 1/{probability['n_samples']} samples"
    print(f"Wrote synthetic-evaluation circuit: {result['circuit']}")
    print(f"Wrote separate ground-truth labels: {result['labels']}")
    print(f"Trigger probability: {rendered} ({probability['method']})")
    print(f"Clean-equivalence check: {result['record']['verification']['status']} ({result['record']['verification']['vectors_checked']} non-triggering vectors)")


def run_synthetic_evaluation(args: argparse.Namespace) -> None:
    """Evaluate synthetic fixtures with clean-only grouped calibration."""
    report = evaluate_synthetic(
        load_detector_config(args.config), synthetic_dir=args.synthetic_dir, data_dir=args.data_dir,
        target=args.alarm_target, resamples=args.bootstrap,
    )
    write_synthetic_evaluation(report, args.output_dir)
    summary = report["summary"]
    print(
        f"Evaluated {summary['cases']} synthetic cases across {len(summary['equivalence_groups'])} groups. "
        f"Wrote {args.output_dir / 'SYNTHETIC_REPORT.md'}; independent benchmark results remain separate."
    )


def run_demo(args: argparse.Namespace) -> None:
    """Start the local dashboard with no external network dependency."""
    try:
        import uvicorn

        from .api.app import create_app
    except ModuleNotFoundError as exc:
        raise ValueError('install the demo dependencies with python -m pip install -e ".[demo]"') from exc
    if not 1 <= args.port <= 65535:
        raise ValueError("port must be between 1 and 65535")
    uvicorn.run(create_app(load_detector_config(args.config)), host="127.0.0.1", port=args.port)


def run_verification(args: argparse.Namespace) -> int:
    """Verify explicit test vectors and preserve failures in the output report."""
    path = circuit_path(args.circuit)
    if args.output is not None and args.output.resolve() in {path.resolve(), args.vectors.resolve()}:
        raise ValueError("choose an output file different from the circuit and vector suite")
    contents = path.read_bytes()
    vector_bytes = args.vectors.read_bytes()
    circuit = parse_bench(contents.decode("utf-8-sig"), name=path.stem)
    suite = parse_vector_suite(vector_bytes)
    evidence = verify_vectors(circuit, suite)
    for case in evidence.cases:
        outputs = ", ".join(f"{net}={value}" for net, value in case.scalar_outputs.items())
        print(f"{case.case_id}\t{case.status}\t{outputs}")
        expected = case.expected_outputs or {}
        for net in case.mismatched_outputs:
            print(f"  {net} expected {expected[net]}, observed {case.scalar_outputs[net]}")
        for net in case.simulator_disagreements:
            print(f"  {net} is {case.scalar_outputs[net]} in scalar simulation and {case.packed_outputs[net]} in packed simulation")

    if args.output is not None:
        report = run_metadata(seed=None, config={
            "circuit": path.as_posix(), "circuit_sha256": sha256(contents).hexdigest(),
            "vectors": args.vectors.as_posix(), "vectors_sha256": sha256(vector_bytes).hexdigest(),
            "simulators": ["scalar", "bit_parallel"],
        })
        report["evidence"] = evidence.model_dump(mode="json")
        write_json(args.output, report)
        print(f"Wrote {args.output}.")
    summary = evidence.summary
    print(
        f"{summary.passed} passed, {summary.output_mismatch} output mismatches, "
        f"{summary.observed} observations, {summary.simulator_disagreement} simulator disagreements."
    )
    if summary.simulator_disagreement:
        return 2
    return int(summary.output_mismatch > 0)


def run_simulation(args: argparse.Namespace) -> None:
    """Compute signal probabilities and optionally record the exact run."""
    graph = NetlistGraph(load_bench(circuit_path(args.circuit)))
    start = perf_counter()
    if args.exact:
        probabilities = exact_probabilities(graph, max_inputs=args.max_inputs)
        method = "exact"
    elif args.sampled is not None:
        probabilities = sampled_probabilities(graph, n_samples=args.sampled, seed=args.seed)
        method = "sampled"
    else:
        probabilities = propagated_probabilities(graph)
        method = "propagated"
    elapsed = perf_counter() - start

    if not args.summary:
        print("Net\tP(1)\tMethod")
        for net in graph.drivers:
            probability = probabilities.get(net)
            if probability is None:
                print(f"{net}\tNot run (cone has more than {args.max_inputs} inputs)\t-")
            else:
                print(f"{net}\t{probability.display()}\t{probability.method}")
    if method == "sampled" and not args.summary:
        print("An unobserved state is reported at the sample resolution (about 1/N).")
    print(f"{graph.circuit.name}: {len(probabilities)} signals using {method} in {elapsed:.3f} s")
    if args.output is not None:
        config = {"circuit": graph.circuit.name, "method": method, "max_inputs": args.max_inputs, "n_samples": args.sampled}
        report = run_metadata(seed=args.seed if method == "sampled" else None, config=config)
        report["elapsed_seconds"] = elapsed
        report["signals_computed"] = len(probabilities)
        if not args.summary:
            report["probabilities"] = {net: probability.model_dump() for net, probability in probabilities.items()}
            report["uncomputed_nets"] = [net for net in graph.order if net not in probabilities]
        write_json(args.output, report)


def main(argv: list[str] | None = None) -> int:
    """Dispatch the selected command and report validation problems plainly."""
    parser = argparse.ArgumentParser(prog="sentinel", description="Defensive gate-level netlist review")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("eval-layers", help="compare fixed model terms on clean and synthetic cases")
    audit = commands.add_parser("benchmarks", help="validate the ISCAS’85 suite and write its audit")
    audit.add_argument("--data-dir", type=Path, default=DATA_DIR)
    audit.add_argument("--output", type=Path, default=Path("results/benchmarks.json"))
    dataset = commands.add_parser("dataset", help="validate the evaluation corpus and create grouped folds")
    dataset.add_argument("--data-dir", type=Path, default=DATA_DIR)
    dataset.add_argument("--review-dir", type=Path, help="an optional directory with circuits/ and reviews/")
    dataset.add_argument("--external-dir", type=Path, help="independent case, passive gate feature, and label CSV tables")
    dataset.add_argument("--netlist-dir", type=Path, help="source netlists plus cases.csv metadata and labels.csv; features are computed locally")
    dataset.add_argument("--output", type=Path, default=Path("results/dataset.json"))
    evaluation = commands.add_parser("eval", help="measure held-out clean alarms and optional external detection")
    scopes = evaluation.add_mutually_exclusive_group()
    scopes.add_argument("--all", dest="scope", action="store_const", const="all", help="evaluate every available group")
    scopes.add_argument("--smoke", dest="scope", action="store_const", const="smoke", help="evaluate the small smoke subset")
    evaluation.set_defaults(scope="all")
    evaluation.add_argument("--data-dir", type=Path, default=DATA_DIR)
    evaluation.add_argument("--review-dir", type=Path, help="an optional directory with independently reviewed cases")
    evaluation.add_argument("--external-dir", type=Path, help="independent case, passive gate feature, and label CSV tables")
    evaluation.add_argument("--netlist-dir", type=Path, help="source netlists plus cases.csv metadata and labels.csv; features are computed locally")
    evaluation.add_argument("--config", type=Path, help="JSON detector settings")
    evaluation.add_argument("--alarm-target", type=float, default=.2, help="maximum observed training group alarm fraction")
    evaluation.add_argument("--bootstrap", type=int, default=2000, help="number of bootstrap draws")
    evaluation.add_argument("--output-dir", type=Path, default=Path("results"))
    profile = commands.add_parser("profile", help="measure scaling on clean benchmark circuits")
    profile.add_argument("--data-dir", type=Path, default=DATA_DIR)
    profile.add_argument("--circuit", action="append", default=[], help="clean benchmark name; repeat to choose a subset")
    profile.add_argument("--config", type=Path, help="JSON detector settings")
    profile.add_argument("--vectors", type=int, default=16384, help="fixed packed and sampled vector count")
    profile.add_argument("--repeats", type=int, default=3, help="wall-time measurements per workload")
    profile.add_argument("--output-dir", type=Path, default=Path("results"))
    synthetic = commands.add_parser("synthetic-build", help="build one textbook-pattern synthetic evaluation fixture")
    synthetic.add_argument("base_circuit", help="pinned ISCAS'85 circuit name, e.g. c17")
    synthetic.add_argument("--trigger-width", type=int, required=True, help="AND trigger width from 2 through 8")
    synthetic.add_argument("--seed", type=int, required=True, help="fixed seed for reproducible placement and trigger inputs")
    synthetic.add_argument("--probability-method", choices=("auto", "exact", "propagated", "sampled"), default="auto")
    synthetic.add_argument("--probability-samples", type=int, default=1_000_000)
    synthetic.add_argument("--verification-vectors", type=int, default=256)
    synthetic.add_argument("--data-dir", type=Path, default=DATA_DIR)
    synthetic.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    synthetic_eval = commands.add_parser("eval-synthetic", help="evaluate synthetic fixtures separately from independent cases")
    synthetic_eval.add_argument("--synthetic-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    synthetic_eval.add_argument("--data-dir", type=Path, default=DATA_DIR)
    synthetic_eval.add_argument("--config", type=Path, help="JSON detector settings")
    synthetic_eval.add_argument("--alarm-target", type=float, default=.2)
    synthetic_eval.add_argument("--bootstrap", type=int, default=2000)
    synthetic_eval.add_argument("--output-dir", type=Path, default=Path("results"))
    demo = commands.add_parser("demo", help="start the local SENTINEL dashboard")
    demo.add_argument("--port", type=int, default=8000)
    demo.add_argument("--config", type=Path, help="JSON detector settings")
    cache = commands.add_parser("cache-demo", help="record clean demo analyses for replay")
    cache.add_argument("--config", type=Path, help="JSON detector settings")
    static = commands.add_parser("report", help="generate a standalone HTML report for a catalog circuit, .bench or structural .v")
    static.add_argument("circuit")
    static.add_argument("--config", type=Path, help="JSON detector settings")
    static.add_argument("--output", type=Path, help="path to the resulting HTML file")
    schemas = commands.add_parser("schemas", help="export versioned JSON schemas")
    schemas.add_argument("--output-dir", type=Path, default=Path("docs/schemas"))
    analysis = commands.add_parser("analyse", aliases=["analyze"], help="rank gates for passive review")
    analysis.add_argument("circuit", help="catalog circuit name or path to a BENCH file")
    analysis.add_argument("--method", choices=("rules", "rarity", "random"), default="rules")
    analysis.add_argument("--top", type=int, help="maximum number of gates to show")
    analysis.add_argument("--config", type=Path, help="JSON detector settings")
    analysis.add_argument("--output", type=Path, help="write machine-readable rankings and reasons")
    verification = commands.add_parser("verify", help="check primary outputs for supplied test vectors")
    verification.add_argument("circuit", help="catalog circuit name or path to a BENCH file")
    verification.add_argument("--vectors", type=Path, required=True, help="JSON file with explicit primary input assignments")
    verification.add_argument("--output", type=Path, help="write the test evidence as JSON")
    simulation = commands.add_parser("sim", help="calculate signal probabilities")
    simulation.add_argument("circuit", help="catalog circuit name or path to a BENCH file")
    methods = simulation.add_mutually_exclusive_group()
    methods.add_argument("--exact", action="store_true", help="exhaustively enumerate small fan-in cones")
    methods.add_argument("--sampled", type=int, metavar="VECTORS", help="estimate from sampled input vectors")
    simulation.add_argument("--seed", type=int, default=DEFAULT_SEED)
    simulation.add_argument("--max-inputs", type=int, default=MAX_EXACT_INPUTS)
    simulation.add_argument("--summary", action="store_true", help="omit per-net values in the terminal and JSON")
    simulation.add_argument("--output", type=Path, help="write machine-readable probabilities and timing")
    args = parser.parse_args(argv)

    try:
        if args.command == "eval-layers":
            from .eval.layers import evaluate_layers
            evaluate_layers(load_detector_config(None))
        if args.command == "benchmarks":
            report = write_audit(args.output, args.data_dir)
            print(f"Validated {len(report['circuits'])} circuits; c17 round trip passed. Wrote {args.output}.")
        if args.command == "schemas":
            export_schemas(args.output_dir)
        if args.command == "dataset":
            run_dataset(args)
        if args.command == "eval":
            run_evaluation(args)
        if args.command == "profile":
            run_profile(args)
        if args.command == "synthetic-build":
            run_synthetic_build(args)
        if args.command == "eval-synthetic":
            run_synthetic_evaluation(args)
        if args.command == "demo":
            run_demo(args)
        if args.command == "cache-demo":
            path = cache_demo(load_detector_config(args.config))
            print(f"Wrote {path}.")
        if args.command == "report":
            path = args.output or Path("results") / f"report-{Path(args.circuit).stem}.html"
            write_static_report(args.circuit, path, load_detector_config(args.config))
            print(f"Wrote {path}.")
        if args.command == "sim":
            run_simulation(args)
        if args.command in {"analyse", "analyze"}:
            run_analysis(args)
        if args.command == "verify":
            return run_verification(args)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"sentinel: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

