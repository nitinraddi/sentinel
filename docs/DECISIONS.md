# Decisions

## Phase 0

- Kept the package at the workspace root so the team can run commands beside the supplied documents. The importable Python code lives under `src/sentinel`.
- Used USC's BENCH mirror because it supplies the named circuit files and preserves the c17 net identifiers used in the study guide. The audit exposes the c6288 gate-count difference alongside the reference value.
- Used a small adjacency index for combinational traversal. A graph-library dependency would add another data representation for the same validation and traversal.
- Kept original benchmark bytes unchanged. The source listing records the SHA-256 of each downloaded file, including its original line endings.
- Scoped the implementation to netlist review, simulation, and defensive reporting. Trojan generation, evasion, and automated trigger activation are outside this build.
