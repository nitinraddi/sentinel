# Evaluation

```text
python -m pip install -e ".[eval]"
python -m sentinel.cli eval --all
```

The command regenerates the [report](../results/REPORT.md), [JSON measurements](../results/evaluation.json), and [figure](../results/clean-false-alarms.svg). `--smoke --output-dir <directory>` runs the same procedure on a smaller set of groups. `--review-dir <directory>` includes independently reviewed cases using the [dataset format](modules/dataset.md).

## Split and operating point

Each equivalence group serves once as the test set. The corresponding training set excludes every circuit and reviewed case in that group. Rule weights are fixed before evaluation. Each method and ablation calibrates its own cutoff using the clean groups in the training set.

For each training group, take the largest gate score observed anywhere in that group. The allowed number of training groups with an alarm is the training target times the number of groups, rounded down. Choose the lowest observed cutoff that keeps the number of training maxima strictly above it within that budget. A test gate is flagged only when its score is strictly above the cutoff. This tie policy can make the cutoff reach the methodâ€™s score ceiling. A fold with that cutoff cannot emit an alarm.

Calibration is specific to the clean benchmarks in each training fold. The configured target applies to training **groups**, while the primary held-out rate counts **circuits**.

## Recorded metrics

- **Clean circuit alarm fraction** is the number of held-out clean circuits with at least one gate above their fold cutoff divided by the number of clean circuits evaluated.
- **Flagged gates per clean circuit** is the count of gates above that circuitâ€™s held-out cutoff. All gates are eligible. The CLI shortlist length has no effect on this metric. The mean weights each circuit equally.
- **Cutoffs at the score ceiling** count clean circuits evaluated with a cutoff at the maximum score allowed by the method. Tied gates are also recorded per circuit.
- **Independent review overlap at K** is a hit if at least one reviewer-identified gate appears in the top K of its held-out circuit. The reviewed annotations are partial. This measures shortlist overlap with the supplied findings.
- **Uncertainty** uses seeded percentile bootstrap intervals by resampling whole held-out equivalence groups. The recorded fold thresholds stay fixed across draws. Folds share training data and the benchmark suite is small. Resampling all-zero outcomes gives a zero-width interval and cannot bound the false-alarm rate on new designs.

The baselines are rarity-only and seeded random gate order. The random run derives a separate reproducible seed per circuit. Each ablation removes one weighted rule term and recalibrates its cutoff without refitting weights. Removing the direct rarity term preserves the existing rarity factor in the output-proximity term.

## Independent gate-level feature tables

```text
sentinel dataset --external-dir data/external --output results/dataset-external.json
sentinel eval --all --external-dir data/external
```

| File | Required columns |
| --- | --- |
| `cases.csv` | `case_id`, `base_circuit`, `equivalence_group`, `gate_count`, `source_url`, `version`, `source_sha256`, `usage_terms` |
| `gates.csv` | `case_id`, `gate_id`, `minority_probability`, `rarity_gain_bits`, `distance_to_output` |
| `labels.csv` | `case_id`, `gate_id`, `label`, `gates_sha256` |

Supply a row for every gate eligible for ranking and use unique, stable, opaque gate IDs within each case. A label is `positive`, `negative`, or `unknown`. An omitted label is unknown. Each annotationâ€™s `gates_sha256` must match the SHA-256 of the unchanged `gates.csv` file. `minority_probability` is the smaller of the probabilities of both logic values under independent, uniform primary inputs. `rarity_gain_bits` is the positive increase in rarity relative to the rarest modeled input, as defined in the [detector notes](modules/detect.md). `distance_to_output` is the shortest gate distance to a primary output. Leave it blank for a gate with no structural path. Producers should document how they measured these features so their values are comparable to the clean calibration features.

The manifest records the declared source digest separately from the verified SHA-256 of each supplied CSV. It requires consistent equivalence groups across variants with a shared base and enforces the catalog group for known benchmarks. Rows are scored using passive measurements before labels enter metric calculations. Each method uses a cutoff set from the other groupsâ€™ clean benchmarks. The external tables have no effect on clean calibration.

Top-K ranks all supplied gates, including gates of unknown status. Its denominator includes only cases with independently confirmed positives. Precision, recall, F1, and average precision pool adjudicated gates across those held-out folds. Unknown gates are excluded and counted. Precision and F1 require both classes, precision is undefined when no adjudicated gate is flagged, and AP requires both classes and groups tied scores together. Recall requires at least one confirmed positive. Top-K and thresholded node metrics get percentile intervals from whole-group bootstrap samples when enough groups are available. Undefined draws are excluded. Average precision is a point estimate. Case-level cutoff and shortest-shortlist misses are listed in the report.

## Synthetic evaluation fixtures

Synthetic fixtures are a separate, supplementary evaluation set. Build one from a pinned ISCAS'85 benchmark with a fixed seed and an AND-trigger width from 2 through 8:

```text
sentinel synthetic-build c17 --trigger-width 4 --seed 2026
sentinel eval-synthetic --synthetic-dir data/synthetic-eval
```

The builder writes a modified `.bench` circuit and a separate `.labels.json` sidecar under `data/synthetic-eval/`. The BENCH file carries a `synthetic-evaluation` marker. The sidecar records the exact added gates, source and base checksums, base equivalence group, seed, probability estimate and method, and clean-equivalence simulation check. The only insertion pattern is an AND-style trigger built from existing nets and a single XOR payload on an existing gate output, following the textbook example in the study guide. The builder never reads detector results, searches for trigger-activating inputs, or tunes for stealth.

`eval-synthetic` scores each circuit using passive circuit features before joining sidecar labels. All base-circuit gates are treated as negatives and the listed added gates as positives. Thresholds come from clean training groups only; derived cases are held out with the equivalence group of their base circuit. Results are written to `results/synthetic-evaluation.json` and `results/SYNTHETIC_REPORT.md`, separate from the clean benchmark results in `results/REPORT.md`. The supplementary report gives sample and group counts by trigger-rarity bin and whole-group bootstrap intervals. Sampled zero-hit estimates stay in an unresolved bin rather than receiving an invented exact rarity.

These insertions are simple evaluation fixtures and may not represent real attacks. They can also share structural habits with the ISCAS design family. Synthetic results do not replace independent-benchmark results or establish general detection performance. A small number of groups produces wide or unavailable intervals.

## Unmeasured outcomes

Independent positive benchmarks are evaluated separately where gate labels are available. Synthetic fixtures are not independent positives. Precision-recall curves, family holdouts, and supervised baselines remain unimplemented. Synthetic comparisons cover only the simple textbook insertions and cannot establish performance on real attacks or eliminate generator bias.

## Direct gate-level netlists

Use this path when the source provides Trojan-infected netlists and published gate annotations. No per-gate feature table is required: SENTINEL parses each original `.bench` or supported structural `.v` file and computes probabilities, graph features, and rankings through its normal pipeline. Source labels are read by the evaluator separately from feature extraction.

```text
sentinel dataset --netlist-dir data/external
sentinel eval --all --netlist-dir data/external
```

Input layout:

```text
data/external/
  cases.csv
  labels.csv
  netlists/<case_id>.bench   # or <case_id>.v
```

`cases.csv` has exactly these columns: `case_id`, `base_circuit`, `equivalence_group`, `source_url`, `version`, `usage_terms`, `published_description`, `trigger_type`, `payload_type`. The manifest records each original file's SHA-256 during dataset validation. Set the base and group from the published source; known ISCAS'85 bases must use their catalog equivalence group. Cases derived from the same base stay in that group.

`labels.csv` has `case_id`, `gate_id`, and optionally `label`. With no `label` column, every listed gate is treated as source-confirmed positive. If present, `label` accepts `positive` or `unknown`. Unlisted gates are always unknown. Gate IDs must match output-net names in the parsed netlist. Do not label the remaining gates negative unless the source independently supports that annotation.

Structural Verilog conversion is deliberately conservative: it accepts flat scalar gate primitives, common AND/NAND/OR/NOR/XOR/XNOR/INV/BUF named-pin cells, and scalar continuous Boolean assignments. It rejects sequential logic, hierarchy, constants, and unmapped technology cells rather than guessing their function. The internal Circuit keeps the source output-net names so published gate labels remain stable. Every parsed circuit is graph-validated before scoring.

The threshold is trained on clean groups only. Clean alarm measurements use the same method-specific group cutoffs. Top-K and positive-gate recall can be measured with positive-only published labels; precision, F1, and average precision remain undefined when the source provides no confirmed negatives. Unknown gates stay in the ranking and are excluded from node metrics. Family-wise results are reported only when family labels are present; otherwise they cannot be separated.

## Extra model terms

Run `sentinel eval-layers` to regenerate [the comparison](../results/LAYERS.md). The original rule shortlist determines connected regions. Other gates count as singleton regions. Add total power share, the dormant flag and capped outlier magnitude divided by three. Each bounded term has fixed weight 0.05 alongside unit weight for rules. Divide by the sum of active weights, including in each leave-one-term-out comparison. Refit only cutoffs on clean training groups. Intervals use whole groups. All six fixtures remain fixed.

Evaluation alone compares fixture minus clean totals, including changes to existing gates, and separately sums the planted gates. The clean reference spread is max minus min across all original shortlisted regions. Region sizes vary, so this descriptive check cannot establish significance.

The combined variant also adds binary rare-input output, unusual region delay and slack outlier indicators from [static timing](modules/timing.md). The same normalization applies to each ablation. Term definitions and weights are fixed independently of the fixtures. Rankings use only the observed graph. Paired differences and annotations are exclusive to evaluation.
