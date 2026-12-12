# Phase 3 · Passive screening

Implemented rule, rarity-only, and seeded random rankings for existing combinational netlists. The output includes score contributions, plain-language reasons, a sampled probability cross-check, and directed edges in each shortlist region. The detector accepts an in-memory circuit and configuration without loading review labels or another circuit.

| Check | Result |
| --- | --- |
| `python -m pytest -q -p no:cacheprovider` | Passed. Tests verify features, region edges, stable ordering, and identical results with and without review sidecars. |
| `sentinel analyse c17 --output results/detection-c17.json` | Produced the [worked ranking](../../results/detection-c17.json). |
| `sentinel analyse c7552 --method rules --output results/detection-c7552-rules.json` | Produced a [ranking on the clean c7552 benchmark](../../results/detection-c7552-rules.json). High rule scores on this benchmark show why the shortlist needs review. |
| `sentinel analyse c7552 --method rarity --output results/detection-c7552-rarity.json` | Recorded the [rarity-only baseline](../../results/detection-c7552-rarity.json). |
| `sentinel analyse c7552 --method random --output results/detection-c7552-random.json` | Recorded the [seeded random baseline](../../results/detection-c7552-random.json). |

The rule weights are explicit settings. Random Forest, logistic regression, learned feature importance, and held-out detection performance are not run. The default dataset has no independent positive cases. Scores have no operating threshold in this phase, so the clean run is evidence of high review scores on clean logic. It does not measure a false-alarm rate.
