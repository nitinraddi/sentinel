# Judge Q&A

**What does the score tell me?** It says which gates to review first. The shortlist includes the exact rule terms that contributed and the method behind each probability. [Saved c17 ranking](../results/detection-c17.json)

**How did you test localization?** The current results measure alarms on held-out clean circuit groups. No compatible independently annotated positive release was verified, so the project does not claim a detection rate. [Evaluation report](../results/REPORT.md) · [Independent data review](PHASE_REPORTS/followup-data.md)

**Can a low alarm count be misleading?** Yes. When the calibrated cutoff equals the score ceiling, the gate score cannot exceed it. We show the affected circuits and the tied gate counts. [Clean benchmark results](../results/evaluation.json)

**Is simulation evidence independently checked?** Each specified vector runs through the scalar and bit-parallel implementations. The evidence records the two output maps and mismatches for the supplied assertions. [c17 verification](../results/verification-c17.json)

**What gets slower on larger designs?** The saved chart breaks out parse, packed evaluation, sampling, and ranking so the added time and tracked allocations can be compared on the same suite. [Scalability measurements](../results/scalability.json)
