# Power model

Relative units, model estimate, not measured power. All assumptions live in [model_config.py](../../src/sentinel/detect/model_config.py).

The packed simulator compares each vector with its predecessor, including across word and batch boundaries. It draws one extra vector for the first pair. For independent vectors P(change) = 2p(1−p). The expected value uses the exact or propagated P(1). Reconvergent inputs can bias propagation. The sampled estimate drives the model. An absolute gap over 0.025 appears in disagreements. A sample with no transitions cannot establish zero activity. Under independent inputs activity largely repeats rarity information.

Dynamic = sampled toggle fraction × type load × (1 + 0.2 × fan-out). Leakage = type leakage × pin count. Total is their sum. Region shares divide connected shortlist component sums by the corresponding whole-circuit totals. Zero denominators give null. A gate is dormant-but-powered when toggle fraction ≤ 0.01, upstream cone ≥ 4 nets and leakage ≥ 1. A region inherits any member flag.

Outlier magnitude is the larger absolute robust z-score of log activity (floored at one transition per sample run) and cone size. Each circuit uses its own median and 1.4826 times median absolute deviation. A zero scale gives zero evidence. Magnitudes reach full ranking weight at 3.

## Worked c17 example

[Net 10](../../results/detection-c17.json) has P(1) = 0.75, so expected toggle probability is 0.375. The seeded sample gives 0.37255859375. One load and two NAND pins give dynamic 0.4470703125 and leakage 1 in relative units.

## How to explain this to a judge

We estimate which parts switch frequently and which still carry a modeled leakage cost when quiet. A high score gives a reviewer a reason to look. Actual chip power depends on technology, layout and workload. [Grouped comparisons](../../results/LAYERS.md) show whether these estimates helped on the fixed fixtures.
