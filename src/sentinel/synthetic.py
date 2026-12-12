"""Build small, labeled synthetic evaluation variants of pinned ISCAS circuits.

This module is an evaluation fixture builder. The passive detector does not import it.
"""

from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import random
import re

from .benchmarks import DATA_DIR, catalog
from .netlist import NetlistGraph, parse_bench, write_bench
from .runs import run_metadata
from .schemas import Circuit, Gate, GateType
from .sim import exact_probabilities, propagated_probabilities, sampled_probabilities
from .sim.probability import DEFAULT_SEED, MAX_EXACT_INPUTS
from .sim.scalar import evaluate_scalar

DEFAULT_OUTPUT_DIR = Path("data/synthetic-eval")
_BASE_VERIFICATION_VECTORS = 256


def _unique_net(prefix: str, occupied: set[str]) -> str:
    candidate = prefix
    suffix = 0
    while candidate in occupied:
        suffix += 1
        candidate = f"{prefix}_{suffix}"
    occupied.add(candidate)
    return candidate


def _trigger_probability(graph: NetlistGraph, net: str, method: str, seed: int, samples: int) -> dict:
    support_bits = 0
    for source in graph.ancestors(net):
        if source in graph.circuit.inputs:
            support_bits += 1
    selected_method = method
    if selected_method == "auto":
        selected_method = "exact" if support_bits <= MAX_EXACT_INPUTS else "propagated"
    if selected_method == "exact":
        probabilities = exact_probabilities(graph, max_inputs=MAX_EXACT_INPUTS, nets=(net,))
        if net not in probabilities:
            raise ValueError(f"{net}: trigger support exceeds the exact limit; choose sampled or propagated")
    elif selected_method == "propagated":
        probabilities = propagated_probabilities(graph)
    elif selected_method == "sampled":
        probabilities = sampled_probabilities(graph, n_samples=samples, seed=seed)
    else:
        raise ValueError(f"unknown trigger probability method {method!r}")
    return {
        **probabilities[net].model_dump(mode="json"),
        "support_primary_inputs": support_bits,
    }


def _check_off_trigger_equivalence(
    base: Circuit, infected: Circuit, trigger_net: str, *, seed: int, vectors: int,
) -> dict:
    """Compare clean outputs only on ordinary random vectors where the trigger is low."""
    base_graph, infected_graph = NetlistGraph(base), NetlistGraph(infected)
    rng = random.Random(seed ^ 0x5EED)
    checked = skipped_trigger_high = 0
    limit = max(vectors * 20, 1024)
    for _ in range(limit):
        vector = {net: rng.randrange(2) for net in base.inputs}
        infected_values = evaluate_scalar(infected_graph, vector)
        if infected_values[trigger_net]:
            skipped_trigger_high += 1
            continue
        base_values = evaluate_scalar(base_graph, vector)
        if any(base_values[out] != infected_values[out] for out in base.outputs):
            raise ValueError("synthetic payload changed an output while its trigger was low")
        checked += 1
        if checked == vectors:
            break
    if checked != vectors:
        raise ValueError("could not collect enough non-triggering vectors to verify clean equivalence")
    return {
        "status": "passed",
        "method": "independent scalar simulation on random vectors with trigger=0",
        "vectors_checked": checked,
        "triggering_vectors_discarded": skipped_trigger_high,
    }


def build_synthetic_case(
    base_name: str,
    *,
    seed: int,
    trigger_width: int,
    data_dir: Path = DATA_DIR,
    output_dir: Path = DEFAULT_OUTPUT_DIR,
    probability_method: str = "auto",
    probability_samples: int = 1_000_000,
    verification_vectors: int = _BASE_VERIFICATION_VECTORS,
) -> dict:
    """Write one seeded AND-trigger/XOR-payload evaluation fixture and its labels."""
    if not re.fullmatch(r"c[0-9]+", base_name):
        raise ValueError("base circuit must be a named ISCAS'85 benchmark such as c17")
    if not 2 <= trigger_width <= 8:
        raise ValueError("trigger width must be between 2 and 8")
    if seed < 0:
        raise ValueError("seed must be non-negative")
    if probability_samples <= 0 or verification_vectors <= 0:
        raise ValueError("sample and verification counts must be positive")

    catalog_data = catalog(data_dir)
    record = catalog_data["circuits"].get(base_name)
    if record is None:
        raise ValueError(f"{base_name!r} is not in the pinned ISCAS'85 catalog")
    source_path = data_dir / f"{base_name}.bench"
    source_bytes = source_path.read_bytes()
    source_sha256 = sha256(source_bytes).hexdigest()
    if source_sha256 != record.get("sha256"):
        raise ValueError(f"{base_name}: benchmark bytes do not match the pinned catalog")
    base = parse_bench(source_bytes.decode("utf-8-sig"), name=base_name)
    original_graph = NetlistGraph(base)

    occupied = set(original_graph.fan_in)
    rng = random.Random(seed)
    all_existing_nets = sorted(original_graph.fan_in)
    targets = list(original_graph.drivers)
    rng.shuffle(targets)
    selected_target = None
    selected_triggers: list[str] | None = None
    for target in targets:
        safe_signals = [net for net in all_existing_nets if net not in original_graph.descendants(target)]
        if len(safe_signals) >= trigger_width:
            selected_target = target
            selected_triggers = sorted(rng.sample(safe_signals, trigger_width))
            break
    if selected_target is None or selected_triggers is None:
        raise ValueError("the base circuit has no payload net with enough acyclic trigger inputs")

    suffix = f"{base_name}_k{trigger_width:02d}_seed{seed:04d}"
    clean_target = _unique_net(f"sentinel_clean_{seed}_{selected_target}", occupied)
    stages: list[Gate] = []
    accumulator = selected_triggers[0]
    for index, trigger_input in enumerate(selected_triggers[1:], start=1):
        out = _unique_net(f"sentinel_trigger_{seed}_{index}", occupied)
        stages.append(Gate(out=out, type=GateType.AND, inputs=(accumulator, trigger_input)))
        accumulator = out
    trigger_net = accumulator
    payload = Gate(out=selected_target, type=GateType.XOR, inputs=(clean_target, trigger_net))

    gates = [
        gate.model_copy(update={"out": clean_target}) if gate.out == selected_target else gate
        for gate in base.gates
    ]
    gates.extend(stages)
    gates.append(payload)
    infected_id = suffix
    infected = Circuit(name=infected_id, inputs=base.inputs, outputs=base.outputs, gates=tuple(gates))
    graph = NetlistGraph(infected)  # raises on undriven nets, duplicate drivers, or cycles

    probability = _trigger_probability(graph, trigger_net, probability_method, seed, probability_samples)
    validation = _check_off_trigger_equivalence(
        base, infected, trigger_net, seed=seed, vectors=verification_vectors,
    )
    serialized = write_bench(infected)
    marked = (
        f"# SENTINEL synthetic-evaluation only; not a source benchmark\n"
        f"# Base circuit: {base_name}; base SHA-256: {source_sha256}\n"
        f"# Published textbook pattern: AND-style trigger feeding one XOR payload.\n"
        f"{serialized}"
    )
    if parse_bench(marked, name=infected_id) != infected:
        raise ValueError("serialized synthetic circuit did not round-trip through the BENCH parser")
    infected_sha256 = sha256(marked.encode("utf-8")).hexdigest()
    circuit_path = output_dir / f"{suffix}.bench"
    label_path = output_dir / f"{suffix}.labels.json"
    label = {
        "schema_version": 1,
        "dataset_kind": "synthetic-evaluation",
        "circuit_id": infected_id,
        "circuit_sha256": infected_sha256,
        "base_circuit": base_name,
        "base_sha256": source_sha256,
        "source_url": catalog_data["source_base"] + source_path.name,
        "equivalence_group": record.get("equivalence_group", base_name),
        "seed": seed,
        "trigger": {
            "net": trigger_net,
            "inputs": selected_triggers,
            "width": trigger_width,
            "gates": [gate.out for gate in stages],
            "probability": probability,
        },
        "payload": {"gate": selected_target, "target_net": selected_target, "type": "XOR"},
        "added_gates": [
            *({"net": gate.out, "type": gate.type.value, "role": "trigger"} for gate in stages),
            {"net": selected_target, "type": "XOR", "role": "payload"},
        ],
        "verification": validation,
        "provenance": "Textbook AND trigger and XOR payload pattern described in SENTINEL_Study_Guide.pdf, Part 3, Section 3.5.",
        **run_metadata(seed=seed, config={
            "generator": "single AND-chain trigger feeding one XOR payload",
            "probability_method_requested": probability_method,
            "verification_vectors": verification_vectors,
        }),
    }

    output_dir.mkdir(parents=True, exist_ok=True)
    circuit_path.write_text(marked, encoding="utf-8", newline="\n")
    label_path.write_text(json.dumps(label, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    readme = output_dir / "README.md"
    if not readme.exists():
        readme.write_text(
            "# Synthetic evaluation fixtures\n\n"
            "Every `.bench` file in this directory is tagged `synthetic-evaluation`. These generated files exist only to evaluate SENTINEL; they are not production designs or representative examples of real attacks. Each circuit has a separate `.labels.json` file. The passive detector does not read label files.\n\n"
            "The builder uses one textbook AND-style trigger and one XOR payload, without detector feedback or trigger-input search. Derived cases inherit their base circuit's equivalence group.\n",
            encoding="utf-8",
            newline="\n",
        )
    return {"circuit": circuit_path, "labels": label_path, "record": label}
