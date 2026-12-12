# SENTINEL status

## Built

The blind detector reads combinational logic, estimates signal probabilities and ranks gates by rarity, rarity gain and output proximity. [Work](modules/demo.md) and the [offline report](../results/report-c17.html) explain each region, its structural output reachability, and its relative [power](modules/power.md) and [delay](modules/timing.md) estimates. Published gate-level data can be supplied as BENCH or supported structural Verilog with case metadata and gate annotations. Unclear or unlisted gates remain unknown.

Model constants are recorded in [the comparison configuration](../results/layers.json).

## Measured

- [Clean evaluation](../results/REPORT.md) found rule alarms on 2 of 11 clean circuits. The cutoff reached the score ceiling for 9 circuits, which makes alarms impossible in those folds.
- [Synthetic evaluation](../results/SYNTHETIC_REPORT.md) covers 6 generated fixtures from 6 groups. These are not independent cases.
- [Layer comparison](../results/layers.json) shows the rules and combined variants each put an added gate in the top 10 on 3 of 6 fixtures. The grouped 95% interval spans 16.7% to 83.3%. Both flagged **0 of 28** added gates at their calibrated cutoffs. Average precision was 0.01523 for rules, 0.01563 with power, 0.01585 with both layers and 0.08496 for rarity alone.
- [Paired comparisons](../results/LAYERS.md) show power increases above the observed clean region spread on 2 fixtures. Planted delay exceeded the clean region spread on 5 fixtures. Critical delay stayed unchanged on 3. Regions varied in size, so these comparisons are descriptive.
- [Runtime and allocation measurements](../results/scalability.json) cover the clean suite. [Vector checks](../results/verification-c17.json) cover supplied c17 examples. [Timestamped replay](../results/demo-cache.json) includes c17 and c7552.

## Not run

No independently annotated Trojan benchmark has been evaluated. The available fixtures cannot establish performance on real attacks. Independent precision and recall, trigger-family holdouts, supervised baselines and generator-bias assessment lack suitable independent groups or labels. Precision-recall curves and gate-level functional influence checks are unimplemented. No silicon measurements, process models or side-channel data are used. See [limitations](LIMITATIONS.md).
