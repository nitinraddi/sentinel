# SENTINEL

SENTINEL reviews combinational gate-level netlists for the METANOIA 2026 hardware security challenge. Its premise is simple: *a suspicious circuit should be investigated, explained and tested, not just flagged.*

## Start here

Run these commands from the project root with Python 3.11 or newer.

```text
python -m pip install -e ".[dev]"
python -m pytest -q
python -m sentinel.cli benchmarks
```

`sentinel benchmarks` validates the bundled source netlists, checks c17 round-trip serialization, and writes the [benchmark audit](results/benchmarks.json) and [source checksums](data/iscas85/SOURCES.md). The Makefile offers `make test` and `make benchmarks` on machines with GNU Make.

## Simulate a circuit

```text
sentinel sim c17 --exact
sentinel sim c17
sentinel sim c7552 --sampled 1000000 --summary
```

The simulation CLI accepts bundled circuit names and local `.bench` paths. See the [simulation module](docs/modules/sim.md) for the input model, probability methods, and interpretation of zero hits.

The project plan and phase checkpoints are in [Decisions](docs/DECISIONS.md) and [Phase reports](docs/PHASE_REPORTS).
