# Phase 0 · Setup and data

The Python package, CLI, circuit schema, and BENCH validation gate are in place. The audit passed for the downloaded USC benchmark suite, including the c17 round trip. The test suite also checks malformed netlists and the c499/c1355 equivalence group.

| Command | Outcome |
| --- | --- |
| `python -m pytest -q -p no:cacheprovider` | Passed |
| `python -m sentinel.cli benchmarks` | Passed. See [generated benchmark audit](../../results/benchmarks.json). |
| `python -m sentinel.cli schemas` | Exported the [circuit schema](../schemas/circuit.schema.json). |

The [source listing](../../data/iscas85/SOURCES.md) contains the recorded counts and checksums. It documents the difference between the source variant and the published c6288 gate count. Port counts were checked for the full suite against the catalog. The initial shell connection to USC failed inside the sandbox. The approved download succeeded, so the bundled dataset consists of source netlists.

Native GNU Make was unavailable on the Windows build host. The commands above ran directly with Python. Pytest's cache directory could not be written by the sandbox, so the gate was rerun with the cache provider disabled.
