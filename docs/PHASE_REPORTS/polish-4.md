# Compute relative static timing and measure full review scalability

Hand calculations, exhaustive path checks, import isolation and profiling passed. Three fixtures left critical delay unchanged. Five planted contributions exceeded the clean region range, with different region sizes. [Detailed results](../../results/LAYERS.md).

```
python -m pytest -q --tb=short tests/test_timing.py tests/test_scalability.py tests/test_detect.py
14 passed in 5.39s
sentinel profile
Measured 11 clean circuits. Wrote results\scalability.json.
sentinel eval-layers
| c17_k02_seed2026 | 1.05 | 22 +1.05 | 2.05 | 2.20 | False |
```
