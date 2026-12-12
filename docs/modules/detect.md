# Detector

`sentinel.detect` ranks gates for review using an observed circuit and explicit settings. The analyser takes an in-memory `Circuit`. Review records and benchmark provenance are handled outside the detector.

## Key idea

The rule score adds weighted contributions for probability rarity, rarity gained relative to a gate’s inputs, and proximity to an output. The weights and limits live in [detector_defaults.json](../../src/sentinel/detector_defaults.json). The rarity-only baseline ranks by modeled minority probability. The random baseline uses a fixed seed. Equal scores are ordered by net ID. Ranks set review priority and have no calibrated meaning as probabilities of malicious intent.

The reported regions are connected components among shortlisted gates. An edge represents a source net feeding a selected gate. Gates may be part of the same wider circuit cone even when they appear in separate review regions.

## Features in each result

| Feature | Definition |
| --- | --- |
| Gate type | BENCH gate primitive driving the net. |
| Probability and sampled probability | The main estimate gives P(1), using exact enumeration within the configured fan-in limit and propagation elsewhere. A seeded sample provides a cross-check. The absolute difference is present when both estimates are numerical. Zero sample hits indicate a resolution of about `1/N`; an exact constant has a numerical probability. |
| Minority probability and its base-10 log | The smaller of P(1) and P(0). The log is absent for an endpoint probability. Endpoint estimates receive zero rarity points. |
| Rarity gain | The positive base-2 log ratio between the smallest positive minority probability on the inputs and the gate’s output minority probability. A missing positive probability gives zero gain. |
| Fan-in, fan-out, and level | Number of input pins, distinct consuming gates, and longest distance from any primary input. |
| Distance and reachable outputs | Shortest gate distance to an output and number of primary outputs structurally reachable. A gate driving an output has distance zero. An unreachable gate has no distance. |
| Output path count | Number of distinct directed paths to primary outputs, including the zero-length path for a gate driving an output. Very large counts are capped at the largest exactly representable JavaScript integer and marked with `output_paths_capped`. |
| Cone primary inputs and cone size | Number of primary inputs that can structurally reach the gate and total upstream nets, excluding the gate’s output net. |
| Shared cone fraction | Fraction of upstream nets that also feed a gate outside the cone containing the reviewed net. |
| Neighbor gate counts | Count by type of distinct upstream and downstream gate neighbors. |
| Parity and AND/OR route flags | Whether every structural output path crosses a downstream XOR/XNOR or AND/NAND/OR/NOR gate, respectively. Paths starting directly at a primary output cross neither. MUX recognition and SCOAP are outside this phase. |

Output paths describe dependencies in the graph. Logic masking can prevent a value change from reaching an output even when a path exists. Probability propagation can also misestimate highly correlated gates.

## c17 worked example

Run `sentinel analyse c17 --output results/detection-c17.json`. In the [saved result](../../results/detection-c17.json), compare `10` and `11`. Both have the same exact minority probability and rarity gain. The explanation for `10` shows a shorter path to a primary output, which accounts for its higher rule score. The [clean c7552 run](../../results/detection-c7552-rules.json) shows why rarity and proximity alone cannot establish malicious intent. Ordinary gates receive high scores and some probability estimates depend on propagation.

## How to explain this to a judge

We show which gate properties caused a net to rank high and how the shortlisted gates are connected. The clean benchmarks demonstrate that unusual logic appears naturally. Measuring detection performance requires independent positive cases and a held-out evaluation.
