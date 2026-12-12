# Decisions

## Phase 0

- Kept the package at the workspace root so the team can run commands beside the supplied documents. The importable Python code lives under `src/sentinel`.
- Used USC's BENCH mirror because it supplies the named circuit files and preserves the c17 net identifiers used in the study guide. The audit exposes the c6288 gate-count difference alongside the reference value.
- Used a small adjacency index for combinational traversal. A graph-library dependency would add another data representation for the same validation and traversal.
- Kept original benchmark bytes unchanged. The source listing records the SHA-256 of each downloaded file, including its original line endings.
- Scoped the detector to blind, passive netlist review. A later, separate evaluation request added only a small synthetic-fixture builder: fixed textbook AND trigger plus one XOR payload, with no detector feedback, stealth optimization, or trigger-activation input generation. The generated circuits and their labels are evaluation-only and kept outside detector inputs.

## Phase 1

- Adopted the revised build prompt’s skeptical review standard and kept the phase gates. Reviewed reconvergent inputs, repeated gate pins, partially populated words, and wide exact cones as concrete failure modes.
- Kept the scalar evaluator independent of the NumPy gate operations so simulator agreement can catch errors in either implementation. The measured simulator run uses bounded batches to control memory use on large netlists.
- Kept sampled values with an unobserved state as `null` in JSON, alongside the sample count and missing state. An exact zero remains a numerical zero.

## Phase 2

- Built intake for independently reviewed netlists alongside the clean benchmark suite. Each review is tied to the exact BENCH bytes by SHA-256 and stored separately from the circuit. The manifest references reviews without embedding their gate annotations.
- Generate one held-out fold per known equivalence group. Every case inherits the group of its declared base circuit. This keeps equivalent benchmarks and derived cases together without using a random split.
- Treat findings in external reviews as partial annotations. Unlisted gates have unknown status. The default manifest contains only the verified clean suite.

## Phase 3

- Shipped a rule ranker with rarity-only and seeded random baselines. The repository contains clean benchmark circuits and partial review support, so supervised performance and learned feature importances remain unmeasured.
- Used sampled probabilities as a separately reported cross-check. This keeps the ranking steady when sampling misses a rare state. Exact constants and propagated endpoint estimates receive zero rarity points, and their explanations use the corresponding method.
- Made each review region a connected component of the shortlisted gates. Reported links are real gate dependencies. This avoids giving any region a trigger or payload label without supporting evidence.

## Phase 4

- Calibrated each method with the maximum gate score from every training equivalence group. A strict cutoff handles ties consistently. Record when that cutoff reaches the score ceiling and prevents any alarm.
- Resampled held-out equivalence groups to calculate uncertainty. Report circuit-weighted alarm fractions and gate counts. Keep the optional overlap with independently reviewed annotations apart from clean alarm counts.
- Reused the same feature extraction and scoring path for analysis and evaluation. The evaluator supplies a separate fixed random seed for each circuit and computes its counts from all gates.

## Phase 5

- Used explicit primary-input vectors and optional expected primary outputs for functional checks. Evidence records the exact file fingerprints and both simulators’ outputs. An observed vector and a passing assertion have separate statuses.
- Report a disagreement between simulators before interpreting assertions. Preserve both output maps so the team can debug the mismatch. Each verifier invocation works from the selected circuit and supplied suite.

## Follow-up

- Kept the evaluations restricted to verified sources. HT-Pred’s public CSV provides circuit-level observations, so it was excluded from localization metrics. The [data review](PHASE_REPORTS/followup-data.md) records the gate-level information still needed.
- Skipped automated activation search and internal signal forcing. Structural output reachability is already part of detector features, and the verifier checks supplied primary-input vectors.
- Profiled timing and allocator-tracked peak memory in separate passes on the same clean workload to avoid mixing tracing overhead with elapsed time.
- Used FastAPI with a compiled React and Cytoscape dashboard. The local Node build succeeded, so the repository ships the built assets for a checkout with no frontend build requirement. The service binds to loopback and reads figures and cached runs from the repository.
- Kept live ranking, recorded replay, and standalone HTML available through the same analysis workflow. The dashboard bounds its graph by including only shortlisted gates and one layer of immediate context.
- Added an opt-in evaluator for passive gate features and independent labels. The ranking receives feature values only. Unknown gates stay eligible for the shortlist and stay out of node-level performance. External cases use the same clean-only group cutoff and the same rule weights, baselines, and ablations.
- Added a distinct `synthetic-evaluation` dataset path after reconsidering the earlier Phase 0 boundary at the user's request. It is not merged into independent-benchmark tables. Evaluation labels are loaded only after scoring; every derived case inherits its pinned base circuit's equivalence group, including the c499/c1355 shared group if either is used.


### Independent source recheck (2026-12-12)

- Rechecked Trust-Hub and found a public third-party archive release `v1.0.0`, but its repository root does not expose a license and its release files could not be inspected. The official Trust-Hub web route did not expose a downloadable case index in this environment, and a direct shell request failed. Do not import or redistribute unverified files. Leave independent positive detection unmeasured until exact case bytes, gate-level annotations, source hashes, base groups, and usable terms are supplied. The supported three-file feature-table handoff is documented in `PHASE_REPORTS/followup-data.md`.


### Direct netlist intake (2026-12-12)

- Followed the user's correction to accept source gate-level netlists and a separate published-gate `labels.csv`; do not require externally prepared `gates.csv`. The pipeline computes passive features from each checksum-pinned source file before evaluation labels are used. `cases.csv` contains provenance and equivalence-group metadata only. Unlisted gates remain unknown. Structural Verilog support is conservative and fails closed on unsupported/sequential cells. Independent results remain blocked until permitted source files and annotations are provided.
