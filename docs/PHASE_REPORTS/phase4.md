# Phase 4 · Held-out clean-circuit evaluation

Implemented leave-one-equivalence-group-out evaluation for the fixed rule ranking. The command recalibrates a clean training-group cutoff for each fold and method, then measures held-out alarms. The output includes both baselines, rule-term ablations, tied scores, thresholds at the score ceiling, gate counts, and grouped bootstrap intervals.

| Command | Outcome |
| --- | --- |
| `python -m pytest -q -p no:cacheprovider` | Passed. Covers threshold ties, exclusion of held-out scores, group resampling, reviewed overlap, and repeatable report generation. |
| `python -m sentinel.cli eval --smoke --output-dir <directory>` | Ran a smaller end-to-end evaluation through the CLI. |
| `python -m sentinel.cli eval --all` | Generated the [results report](../../results/REPORT.md), [measurements](../../results/evaluation.json), and [figure](../../results/clean-false-alarms.svg). |

The default data supports clean alarm measurements. In several folds the cutoff reached the rule score ceiling and suppressed all alarms. The report includes this failure mode alongside the clean alarm rate. The default data has no confirmed-positive examples, so supervised comparison, positive performance, trigger-family holdouts, and stealth measurements remain not run.
