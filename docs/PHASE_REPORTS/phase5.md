# Phase 5 · Functional verification with explicit vectors

Implemented `sentinel verify` for explicit primary-input vectors. It validates the circuit name and ports, compares independent scalar and bit-parallel simulations, and records expected outputs and mismatches. Both file checksums and the source commit are recorded in the evidence.

| Command | Outcome |
| --- | --- |
| `python -m pytest -q -p no:cacheprovider` | Passed. Tests cover known c17 outputs, partial assertions, mismatches, observations, simulator disagreements, and packed batch alignment. |
| `sentinel verify c17 --vectors data/checks/c17-vectors.json --output results/verification-c17.json` | Ran the bundled c17 suite and saved the [measured evidence](../../results/verification-c17.json). |
| `sentinel schemas` | Exported the [vector suite](../schemas/vector-suite.schema.json) and [verification evidence](../schemas/evidence.schema.json) contracts. |

The Phase 5 alternative verifies specified functional behavior. The original gate requiring automated Trojan-trigger evidence remains open. Confirmation rates for generated Trojans and a false-positive filter evaluated on flagged nets are not run.
