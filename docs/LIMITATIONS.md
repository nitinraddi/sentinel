# Limitations

- The parser and simulators cover combinational digital gates. Sequential logic, analog effects, physical chips, and side channels are outside the implemented scope.
- Rarity and structural reachability describe the model and the circuit graph. Neither establishes malicious intent. A structural path can be blocked by logic values.
- Probability estimates assume uniform, independent primary inputs. Propagated values can be inaccurate when upstream logic reconverges. Sampled zero hits indicate an approximate resolution of `1/N` for an unseen state.
- Functional evidence covers only the supplied vectors and asserted primary outputs. The automated activation search and internal signal forcing are unimplemented.
- The default independent evaluation contains clean benchmarks only. A separate [synthetic report](../results/SYNTHETIC_REPORT.md) measures a small set of textbook-pattern fixtures: the rules ranker places an inserted gate in the top 5 for 2 of 6 cases, while its clean-calibrated threshold detects 0 of 28 added gates. These results are weak, uncertain, and do not measure real Trojan detection. No compatible independently gate-labeled Trojan set was verified; supervised comparison remains unmeasured. See the [independent data review](PHASE_REPORTS/followup-data.md).
- Peak allocation in the [scalability chart](../results/scalability.svg) comes from the Python allocation tracer. It does not represent total process memory.

Power estimates use relative units and assumed loads. No physical side-channel analysis or chip power measurement is performed. Activity under independent vectors largely repeats rarity.

[Timing](modules/timing.md) uses assumed relative delays. Structural path length cannot predict clock sign-off or physical delays.
