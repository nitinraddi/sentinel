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

## Unmeasured outcomes

The default evaluation contains the clean ISCAS’85 benchmarks. Trust-Hub and other external positive benchmarks were not evaluated. Node precision, recall, F1, average precision, Trojan top-K detection, precision–recall curves, family holdouts, the stealth curve, and supervised baselines are not run. They need independent confirmed examples with the corresponding annotations. The clean comparison also cannot measure generator bias. A detector trained on generated examples could learn the generator’s habits, so supervised results would need separately sourced positives and circuit- and family-level holdouts.
