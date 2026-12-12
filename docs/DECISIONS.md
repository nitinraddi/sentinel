# Decisions

## Phase 0

- Kept the package at the workspace root so the team can run commands beside the supplied documents. The importable Python code lives under `src/sentinel`.
- Used USC's BENCH mirror because it supplies the named circuit files and preserves the c17 net identifiers used in the study guide. The audit exposes the c6288 gate-count difference alongside the reference value.
- Used a small adjacency index for combinational traversal. A graph-library dependency would add another data representation for the same validation and traversal.
- Kept original benchmark bytes unchanged. The source listing records the SHA-256 of each downloaded file, including its original line endings.
- Scoped the implementation to netlist review, simulation, and defensive reporting. Trojan generation, evasion, and automated trigger activation are outside this build.

## Phase 1

- Adopted the revised build prompt’s skeptical review standard and kept the phase gates. Reviewed reconvergent inputs, repeated gate pins, partially populated words, and wide exact cones as concrete failure modes.
- Kept the scalar evaluator independent of the NumPy gate operations so simulator agreement can catch errors in either implementation. The measured simulator run uses bounded batches to control memory use on large netlists.
- Kept sampled values with an unobserved state as `null` in JSON, alongside the sample count and missing state. An exact zero remains a numerical zero.

## Phase 2

- Built intake for independently reviewed netlists alongside the clean benchmark suite. Each review is tied to the exact BENCH bytes by SHA-256 and stored separately from the circuit. The manifest references reviews without embedding their gate annotations.
- Generate one held-out fold per known equivalence group. Every case inherits the group of its declared base circuit. This keeps equivalent benchmarks and derived cases together without using a random split.
- Treat findings in external reviews as partial annotations. Unlisted gates have unknown status. The default manifest contains only the verified clean suite.
