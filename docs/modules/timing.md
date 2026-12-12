# Static timing

[Configuration](../../src/sentinel/detect/model_config.py) assigns one relative delay unit per gate plus 0.05 per downstream gate. Integer ticks avoid rounding path lengths. Inputs arrive at zero. No cell library, routing, clock constraints, post-layout effects or process variation enter this assumed model.

A gate arrives after its latest input plus its own delay. The latest output sets the deadline. Following maximizing predecessors gives one critical path. A reverse pass finds the longest remaining delay to an output. Required time is deadline minus that delay. Slack is required time minus arrival. Disconnected nets have null required time and slack.

A near-critical input-to-output path reaches at least 95% of the maximum delay. Histograms count distinct paths by prefix length, pruning prefixes that cannot reach the threshold. Counts are decimal strings to preserve large integers. A gate is near-critical if any qualifying path includes it. These are structural paths and may be logically impossible.

For each connected shortlist, minimum finite slack determines its longest through-path. A separate pass counts delay only at member gates and maximizes this sum over complete paths. This gives the region's maximum contribution, which can differ from an actual change observed in a paired evaluation.

- An output driver with a gate input of modeled minority probability in (0, 0.01] gets a rare-input indicator.
- A region is unusual when its contribution is at most 10% of the critical delay and at least 1.5 times a comparable gate delay. Use the median of the circuit's per-type medians for the member gates, counting repeats.
- Absolute robust slack z-score at least 3 marks a gate outlier. Use the [power model](power.md) scaling rule on connected gate slacks.

[Evaluation only](../../results/LAYERS.md) compares the paired critical delays and arrival changes for outputs downstream of added gates. The planted gates' maximum contribution is compared with the full range of clean shortlisted region contributions. Region sizes differ. Extra logic may fit in slack without changing critical delay.
