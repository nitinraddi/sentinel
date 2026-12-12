# Phase 2 · Defensive dataset intake

This phase implements the defensive dataset workflow. The original Trojan-insertion gate remains open. The workflow validates existing circuits and their provenance, supports separate human review annotations, and generates leave-one-equivalence-group-out folds. It keeps c499, c1355, and any reviews derived from either benchmark in the same group.

| Command | Outcome |
| --- | --- |
| `sentinel dataset` | Validated the clean benchmark suite and created grouped folds. The [generated manifest](../../results/dataset.json) records case and group counts. |
| `sentinel schemas` | Exported the [review annotation schema](../schemas/review-annotation.schema.json). |
| `python -m pytest -q -p no:cacheprovider` | Passed. Tests cover file integrity, repeatability, mismatched reviews, unchanged source files, and disjoint groups. |

The test runner initially failed to access its temporary fixture directory under the Windows sandbox. The approved run passed with the same tests. Submitted reviews were exercised with ordinary test circuits. The default dataset has no independently reviewed positives. Detector performance and trigger-rarity results are not run.

The checksum establishes file identity. Reviewers provide the correct base-circuit provenance, and gates absent from a review have unknown status. Group separation covers the equivalences recorded in the catalog.
