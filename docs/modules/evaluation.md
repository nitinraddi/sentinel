# Evaluation module

`sentinel.eval.evaluation` runs fixed ranking methods and tests their clean alarm counts under held-out circuit groups. `sentinel.eval.metrics` sets the cutoff and estimates sampling uncertainty. `sentinel.eval.report` draws a chart and a Markdown table from the same results as the JSON output.

## Key idea

Each gate receives a ranking score. A threshold says when a score generates an alarm. The evaluator chooses the threshold without using the group being tested, then counts every gate above that threshold. It repeats the procedure for the baselines and for versions of the rules with one contribution removed.

## c17 worked example

Run `sentinel eval --all` and find c17 in the [clean-circuit table](../../results/REPORT.md). In the [JSON results](../../results/evaluation.json), inspect the rule calibration record for the held-out group `c17`. The cutoff comes from `training_group_maxima`, which contains the other clean groups. The per-circuit row records how many c17 gates were above or tied at that cutoff.

## How to explain this to a judge

We measure how noisy our review rules are on known clean circuits. Related circuits stay together so their equivalent designs never set each other’s threshold. We report cutoff saturation explicitly because a rule that cannot emit an alarm can look good on a clean-only test.
