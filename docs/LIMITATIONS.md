# Limitations

- The parser and simulators cover combinational digital gates. Sequential logic, analog effects, physical chips, and side channels are outside the implemented scope.
- Rarity and structural reachability describe the model and the circuit graph. Neither establishes malicious intent. A structural path can be blocked by logic values.
- Probability estimates assume uniform, independent primary inputs. Propagated values can be inaccurate when upstream logic reconverges. Sampled zero hits indicate an approximate resolution of `1/N` for an unseen state.
- Functional evidence covers only the supplied vectors and asserted primary outputs. The automated activation search and internal signal forcing are unimplemented.
- The default evaluation contains clean benchmarks only. The [evaluation report](../results/REPORT.md) measures clean alarm behavior and documents cutoff saturation. Positive detection, precision–recall curves, supervised comparison, and rarity-bin results remain unmeasured. See the [data review](PHASE_REPORTS/followup-data.md).
- Peak allocation in the [scalability chart](../results/scalability.svg) comes from the Python allocation tracer. It does not represent total process memory.
