# Evaluation

```text
python -m pip install -e ".[eval]"
python -m sentinel.cli eval --all
```

The command regenerates the [report](../results/REPORT.md), [JSON measurements](../results/evaluation.json), and [figure](../results/clean-false-alarms.svg). `--smoke --output-dir <directory>` runs the same procedure on a smaller set of groups. `--review-dir <directory>` includes independently reviewed cases using the [dataset format](modules/dataset.md).

## Split and operating point

Each equivalence group serves once as the test set. The corresponding training set excludes every circuit and reviewed case in that group. Rule weights are fixed before evaluation. Each method and ablation calibrates its own cutoff using the clean groups in the training set.

For each training group, take the largest gate score observed anywhere in that group. The allowed number of training groups with an alarm is the training target times the number of groups, rounded down. Choose the lowest observed cutoff that keeps the number of training maxima strictly above it within that budget. A test gate is flagged only when its score is strictly above the cutoff. This tie policy can make the cutoff reach the method’s score ceiling. A fold with that cutoff cannot emit an alarm.

Calibration is specific to the clean benchmarks in each training fold. The configured target applies to training **groups**, while the primary held-out rate counts **circuits**.

## Recorded metrics

- **Clean circuit alarm fraction** is the number of held-out clean circuits with at least one gate above their fold cutoff divided by the number of clean circuits evaluated.
- **Flagged gates per clean circuit** is the count of gates above that circuit’s held-out cutoff. All gates are eligible. The CLI shortlist length has no effect on this metric. The mean weights each circuit equally.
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

Supply a row for every gate eligible for ranking and use unique, stable, opaque gate IDs within each case. A label is `positive`, `negative`, or `unknown`. An omitted label is unknown. Each annotation’s `gates_sha256` must match the SHA-256 of the unchanged `gates.csv` file. `minority_probability` is the smaller of the probabilities of both logic values under independent, uniform primary inputs. `rarity_gain_bits` is the positive increase in rarity relative to the rarest modeled input, as defined in the [detector notes](modules/detect.md). `distance_to_output` is the shortest gate distance to a primary output. Leave it blank for a gate with no structural path. Producers should document how they measured these features so their values are comparable to the clean calibration features.

The manifest records the declared source digest separately from the verified SHA-256 of each supplied CSV. It requires consistent equivalence groups across variants with a shared base and enforces the catalog group for known benchmarks. Rows are scored using passive measurements before labels enter metric calculations. Each method uses a cutoff set from the other groups’ clean benchmarks. The external tables have no effect on clean calibration.

Top-K ranks all supplied gates, including gates of unknown status. Its denominator includes only cases with independently confirmed positives. Precision, recall, F1, and average precision pool adjudicated gates across those held-out folds. Unknown gates are excluded and counted. Precision and F1 require both classes, precision is undefined when no adjudicated gate is flagged, and AP requires both classes and groups tied scores together. Recall requires at least one confirmed positive. Top-K and thresholded node metrics get percentile intervals from whole-group bootstrap samples when enough groups are available. Undefined draws are excluded. Average precision is a point estimate. Case-level cutoff and shortest-shortlist misses are listed in the report.

## Unmeasured outcomes

The default evaluation contains the clean ISCAS’85 benchmarks. Trust-Hub and other external positive benchmarks were not evaluated. The checkout contains no positive-case performance measurements. Precision–recall curves, family holdouts, the stealth curve, and supervised baselines remain unimplemented. The clean comparison also cannot measure generator bias. A detector trained on generated examples could learn the generator’s habits, so supervised results would need separately sourced positives and circuit- and family-level holdouts.
