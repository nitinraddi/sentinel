# SENTINEL

SENTINEL reviews combinational gate-level netlists for the METANOIA 2026 hardware security challenge. Its premise is simple: *a suspicious circuit should be investigated, explained and tested, not just flagged.*

[Project status](docs/STATUS.md) · [Offline investigation](results/report-c17.html) · [Power and timing comparison](results/LAYERS.md)

Screening aid. Not a proof of malicious intent. No independent Trojan benchmark has been evaluated.

## Start here

Run these commands from the project root with Python 3.11 or newer.

```text
python -m pip install -e ".[dev,eval,demo]"
python -m sentinel.prepare
python -m pytest -q
python -m sentinel.cli benchmarks
```

Run `python -m sentinel.prepare` once with network access to download missing USC netlists and reconstruct the fixed fixtures locally. Existing files must match the pinned hashes. The checkout includes the catalog and saved results for offline replay.

`sentinel benchmarks` validates the local source netlists, checks c17 round-trip serialization, and writes the [benchmark audit](results/benchmarks.json) and [source checksums](data/iscas85/SOURCES.md). The Makefile offers `make test` and `make benchmarks` on machines with GNU Make.

## Simulate a circuit

```text
sentinel sim c17 --exact
sentinel sim c17
sentinel sim c7552 --sampled 1000000 --summary
```

The simulation CLI accepts catalog circuit names and local `.bench` paths. See the [simulation module](docs/modules/sim.md) for the input model, probability methods, and interpretation of zero hits.

## Prepare an evaluation dataset

```text
sentinel dataset
```

This checks the clean benchmark files against their pinned checksums and writes a [dataset manifest](results/dataset.json) with grouped holdouts. Use `sentinel dataset --review-dir <directory>` to index existing netlists with independently reviewed gate annotations. The [dataset module](docs/modules/dataset.md) describes the expected files and the limits of the resulting labels.

## Rank gates for review

```text
sentinel analyse c17 --output results/detection-c17.json
sentinel analyse c7552 --top 10
sentinel analyse c7552 --method rarity
```

`analyse` prints the shortlist and reasons. The JSON includes probability methods, structural features, score contributions, connected regions and a combined review for every shortlisted gate. [Power](docs/modules/power.md) and [timing](docs/modules/timing.md) use assumed relative units. The original ranking stays separate from the experimental variants. The scores are review priorities. See the [detector module](docs/modules/detect.md) for the rules and how to read them.

## Evaluate clean-circuit alarms

```text
python -m sentinel.cli eval --all
```

This regenerates the [evaluation report](results/REPORT.md) and [alarm chart](results/clean-false-alarms.svg). The [evaluation notes](docs/EVALUATION.md) explain the held-out folds, threshold, and bootstrap intervals.

If independent gate-level measurements and annotations are available, pass `--external-dir data/external` to `sentinel dataset` or `sentinel eval --all`. The [feature-table contract](docs/EVALUATION.md#independent-gate-level-feature-tables) describes the required files. The default evaluation uses the clean suite.

For published gate-level Trojan netlists, use `--netlist-dir data/external`. SENTINEL accepts original `.bench` files or supported structural `.v`, computes ranking features itself, and reads only the separate `labels.csv` for source-confirmed Trojan gates. See the [direct netlist contract](docs/EVALUATION.md#direct-gate-level-netlists).

For supplementary synthetic-only measurements, `sentinel synthetic-build c17 --trigger-width 4 --seed 2026` writes a textbook-pattern fixture and separate labels under `data/synthetic-eval/`. `sentinel eval-synthetic` reports rarity-binned results to [SYNTHETIC_REPORT.md](results/SYNTHETIC_REPORT.md). These results stay separate from independent benchmarks and do not establish performance on real attacks.

Run `sentinel profile` for the [clean-circuit scalability measurements](results/scalability.json) and [chart](results/scalability.svg). The [profiling notes](docs/modules/scalability.md) define what is timed and what the memory values include.

Run `sentinel eval-layers` to regenerate [grouped layer comparisons](results/LAYERS.md) and all ablations. The [status page](docs/STATUS.md) distinguishes top-K hits from alarms.

## Check primary outputs against expected values

```text
sentinel verify c17 --vectors data/checks/c17-vectors.json --output results/verification-c17.json
```

The verifier runs each supplied vector through both simulators and records the primary outputs, any unmet expectations, and any simulator disagreement. See the [verification module](docs/modules/verify.md) and the [saved c17 evidence](results/verification-c17.json).

## Run the local demo

```text
sentinel demo
```

Open `http://127.0.0.1:8000` after starting the server. Use `sentinel demo --port 8017` if that port is occupied. When live c17 is unavailable the dashboard opens the saved recording automatically. The checkout includes the dashboard bundle and recorded runs. Choose **Cached replay** to use the saved analyses or open the [standalone c17 report](results/report-c17.html) directly in a browser. `sentinel cache-demo` refreshes the recorded reviews. `sentinel report c17` regenerates the standalone report. For a local netlist, use `sentinel report path/to/circuit.bench` or `sentinel report path/to/circuit.v`. GNU Make users can start the server with `make demo`.

See the [demo walkthrough](docs/DEMO_SCRIPT.md), [architecture](docs/ARCHITECTURE.md), [threat model](docs/THREAT_MODEL.md), [limitations](docs/LIMITATIONS.md), and [judge Q&A](docs/JUDGE_QA.md).

The project plan and phase checkpoints are in [Decisions](docs/DECISIONS.md) and [Phase reports](docs/PHASE_REPORTS).
