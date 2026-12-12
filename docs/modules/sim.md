# Simulation and signal probability

`sentinel.sim` runs combinational gates and measures how often each net reads 1. The probability engines assume independent, uniformly distributed primary inputs. Real traffic can have a different input distribution.

## Key idea

The scalar implementation evaluates a gate for one input assignment. The packed implementation evaluates many assignments by letting each bit of a NumPy word carry a separate assignment. Padding in the final word is excluded from the count.

The `exact` method enumerates all assignments to the primary inputs of a small fan-in cone. Large cones are listed as uncomputed in exact-only mode. The `propagated` method combines probabilities gate by gate, assuming local independence. That assumption can fail where two gate inputs share upstream logic. The `sampled` method counts states observed in a seeded random sample. When a state has no hits, the report shows a resolution of about `1/N` alongside the sample count. This resolution is a rule of thumb. A statistical confidence bound requires a separate calculation.

## c17 worked example

With `sentinel sim c17 --exact`, find net `22` in the [exact output](../../results/sim-c17-exact.json). It receives nets `10` and `16`, which both depend on primary input `3`. Now run `sentinel sim c17` or compare the [propagated output](../../results/sim-c17-propagated.json). Applying the independence assumption changes the estimate for that gate.

## How to explain this to a judge

We state the input model before computing probabilities. We enumerate small cones to get exact results, propagate approximate values through larger circuits, and use independently sampled inputs as a cross-check. Each result carries its method because the three approaches have different limitations.
