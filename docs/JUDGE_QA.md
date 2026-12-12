# Judge Q&A

**What does the score tell me?** It says which gates to review first. The shortlist includes the exact rule terms that contributed and the method behind each probability. [Saved c17 ranking](../results/detection-c17.json)

**How did you test localization?** We report two separate evaluations. On six synthetic textbook-pattern fixtures, the rules ranker put an inserted gate in the top 5 for 2 cases, but its clean-calibrated threshold detected 0 of 28 inserted gates. No compatible independently annotated Trojan benchmark release was verified, so this is not a real-attack detection rate. [Synthetic report](../results/SYNTHETIC_REPORT.md); [clean evaluation](../results/REPORT.md); [independent data review](PHASE_REPORTS/followup-data.md).

**Can a low alarm count be misleading?** Yes. When the calibrated cutoff equals the score ceiling, the gate score cannot exceed it. We show the affected circuits and the tied gate counts. [Clean benchmark results](../results/evaluation.json)

**Is simulation evidence independently checked?** Each specified vector runs through the scalar and bit-parallel implementations. The evidence records the two output maps and mismatches for the supplied assertions. [c17 verification](../results/verification-c17.json)

**What gets slower on larger designs?** The saved chart breaks out parse, packed evaluation, sampling, full review, power and timing so the added time and tracked allocations can be compared on the same suite. [Scalability measurements](../results/scalability.json)

**Did the extra layers help?** Rules and the combined variant both found an added gate in the top 10 for 3 of 6 fixtures. Average precision went from 0.01523 to 0.01585. Rarity alone scored 0.08496. These results provide little support for a ranking benefit. [Layer comparison](../results/LAYERS.md)

**Can we measure power and speed?** The netlist supplies connectivity. We assume gate costs and estimate switching and delay in relative units. Measured software runtime is a separate quantity. [Model example](../results/detection-c17.json) and [runtime chart](../results/scalability.svg)
