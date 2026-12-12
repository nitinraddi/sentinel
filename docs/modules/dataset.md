# Evaluation dataset

`sentinel.eval.dataset` validates clean and independently reviewed netlists, records their provenance, and creates reproducible training and test membership for later evaluation.

## Key idea

The benchmark catalog pins each file’s SHA-256. A review points to a circuit by file name and checksum and references gate output IDs in that circuit. Only the evaluation intake reads the review sidecars. The manifest records their paths and checksums, while the BENCH files remain the input to circuit analysis.

Each case belongs to an equivalence group. One fold holds out that entire group, including reviewed cases derived from any of its benchmarks. The intake checks for byte-identical duplicates and relies on catalog entries and reviewer-supplied provenance to identify other equivalent circuits.

## c17 worked example

Run `sentinel dataset` and find `cases.c17` in the [manifest](../../results/dataset.json). The entry points to the official benchmark file and carries its checksum. In the fold with `held_out_group` set to `c17`, the test list contains c17 and the training list contains the other groups. A reviewed case whose base circuit is c17 joins the same test list.

## Index existing reviewed cases

Pass a directory containing `circuits/<case>.bench` and `reviews/<case>.review.json` for each case. The [review schema](../schemas/review-annotation.schema.json) requires a matching `circuit_id`, a known `base_circuit`, the circuit’s `circuit_sha256`, a `source` identifying the review, and `flagged_gates` containing the exact gate output IDs recorded by the reviewer. The review covers the listed gates. All other gates in that circuit have unknown review status.

```text
sentinel dataset --review-dir ./reviewed --output results/dataset-reviewed.json
```

## How to explain this to a judge

We check source files before using them and keep related designs together during evaluation. For example, c499 and c1355 go into the same fold because they implement equivalent behavior. That prevents a held-out test from scoring the model on a design whose equivalent was already in the training set.


## Score original gate-level netlists

For independently published Trojan cases, place the original files in `netlists/`, case provenance and base-group metadata in `cases.csv`, and only source-supported gate labels in `labels.csv`:

```text
data/external/
  cases.csv
  labels.csv
  netlists/<case_id>.bench   # or structural .v
```

Run `sentinel dataset --netlist-dir data/external` to validate and fingerprint the source files. Run `sentinel eval --all --netlist-dir data/external` to compute SENTINEL features from those netlists and score them by grouped holdout. The label file lists published positive gates and may mark unclear annotations `unknown`; every unlisted gate also remains unknown. There is no externally prepared feature file in this path. For required columns and the supported structural Verilog subset, see [evaluation](../EVALUATION.md#direct-gate-level-netlists).
