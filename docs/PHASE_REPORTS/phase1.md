# Phase 1 · Netlist core and simulation

Implemented scalar and packed gate evaluation, exact enumeration by fan-in cone, approximate probability propagation, and seeded Monte Carlo. The simulator treats repeated pins according to their gate truth tables and excludes padding bits from counts.

| Command | Outcome |
| --- | --- |
| `python -m pytest -q -p no:cacheprovider` | Passed. Covers scalar and packed agreement on the full benchmark suite, the c17 truth table, wide exact cones, and sample resolution. |
| `sentinel sim c17 --exact --output results/sim-c17-exact.json` | Matched the expected [c17 probabilities](../../results/sim-c17-exact.json). |
| `sentinel sim c17 --output results/sim-c17-propagated.json` | Recorded the [approximation](../../results/sim-c17-propagated.json) for comparison. |
| `sentinel sim c7552 --sampled 1000000 --summary --output results/sim-c7552-sampled.json` | Recorded the [measured runtime](../../results/sim-c7552-sampled.json) for packed sampling. |

The timing includes random input generation, gate simulation, and signal counting. It excludes BENCH parsing and JSON writing. Exact enumeration has exponential cost in the size of the fan-in cone. Propagation is approximate when gate inputs share upstream logic. Sampling resolution gives no guarantee that a state is unreachable.

The editable install and `sentinel` executable were exercised in a workspace-local virtual environment on Windows. The build host's sandbox blocked temporary files during the initial install attempt. The approved workspace-local install succeeded.

The revised prompt leaves the phase gates in place. Phase 2's insertion gate is outside the defensive build scope. Passive screening on existing netlists is a viable next milestone with its own evaluation criteria.
