# Follow-up · Synthetic evaluation fixtures

The scope request for a labelled evaluation set was accepted in a constrained form. The builder implements the published study-guide pattern: an AND-style trigger of 2–8 existing nets feeding one XOR payload on an existing gate output. The evaluator reads the sidecar labels only after passive feature scoring. Detector imports are guarded by the detector-blindness test.

Six seeded fixtures were built from pinned ISCAS'85 circuits (`c17`, `c432`, `c880`, `c1908`, `c3540`, and `c5315`). The builder validates each output circuit, checks acyclicity and checks clean equivalence on 256 deterministic vectors where the trigger is low. Trigger probability is recorded with its engine (`exact` or `propagated`). The derived cases inherit the base circuit's equivalence group.

| Command | Verified outcome |
| --- | --- |
| `sentinel synthetic-build ...` for each fixture | Six marked `.bench` files and separate label sidecars created under `data/synthetic-eval/`. |
| `sentinel eval-synthetic --synthetic-dir data/synthetic-eval --bootstrap 1000 --output-dir results` | Six cases across six groups evaluated; output written to the separate synthetic JSON and Markdown reports. |
| `pytest tests/test_synthetic.py tests/test_detect.py` | 11 passed, including validity, group-held-out scoring, separate labels and detector-blindness checks. |
| `sentinel eval --all` | Regenerated clean-only `results/REPORT.md`; synthetic results remain separate. |

On the rules ranking, at least one inserted gate appeared in the top 5 for 2/6 cases (33.3%; whole-group 95% bootstrap interval 0%–66.7%), top 10 for 3/6 (50%; 16.7%–83.3%), and top 20 for 3/6 (50%; 16.7%–83.3%). The clean-calibrated thresholded node metrics detected 0 of 28 inserted gates in this fixture set. These results show weak performance at the calibrated operating point and substantial uncertainty; top-K overlap should not be read as a real-attack detection rate.

The supplementary [synthetic report](../../results/SYNTHETIC_REPORT.md) and [evaluation documentation](../EVALUATION.md#synthetic-evaluation-fixtures) state the rarity bins, group counts, limitations, and separation from independently labeled benchmarks. The fixtures cover one simple textbook insertion pattern and six base designs, so they do not establish generalization to real Trojans.
