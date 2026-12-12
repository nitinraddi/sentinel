# Follow-up · External gate-level evaluation

`sentinel dataset` and `sentinel eval` now accept an optional directory with independent passive gate measurements and annotations. Input validation checks table shape, gate counts, group consistency, and the checksum linking labels to the measurement file. Scoring uses only the passive features. The evaluator computes top-K hits, adjudicated node metrics, grouped intervals for hit rates and thresholded metrics, and per-case misses. The same methods and weights are used for clean and external folds. Saved external detections appear on the Results page when a compatible evaluation exists.

| Command | Verified outcome |
| --- | --- |
| `python -m pytest -q -p no:cacheprovider` | Passed, including tie handling, preservation of unknown ranks, checksum mismatch, held-out calibration, and the external CLI path. |
| `sentinel dataset --external-dir <test-table-directory>` | Confirmed the test case joined the same held-out group as c499 and c1355. |
| `sentinel eval --all` | Regenerated the [default report](../../results/REPORT.md) with the same clean scores, cutoffs, and alarm counts across every method. |
| `npm test` in `web/` against a Git archive with test-only annotations | Passed, including rendering the external detection table and the offline demo. |

No compatible independently labeled external gate table is bundled or available in this run. The test-only measurements were generated into an isolated archive and are absent from the default results. Positive-case detection rates, supervised models, family holdouts, and stealth curves remain unmeasured. The [evaluation documentation](../EVALUATION.md#independent-gate-level-feature-tables) defines the input needed to run them.

## Later update: supplementary synthetic fixtures

A later scope request added a small synthetic evaluation set using one textbook AND-trigger and XOR-payload pattern. It is evaluated separately from independent benchmarks; it does not change the statement above that no independently labeled table was bundled for that run. See the [synthetic evaluation phase report](synthetic-evaluation.md), [separate results](../../results/SYNTHETIC_REPORT.md), and [synthetic fixture instructions](../EVALUATION.md#synthetic-evaluation-fixtures). Synthetic performance is limited and is not evidence of real-attack generalization.
