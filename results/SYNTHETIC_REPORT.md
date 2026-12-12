# Synthetic evaluation results

These measurements use only generated `synthetic-evaluation` fixtures. They are separate from the clean benchmark results in [REPORT.md](REPORT.md). The evaluator validates sidecar files. The detector receives only the observed circuit and settings.

Cases: 6 · base circuits: c17, c1908, c3540, c432, c5315, c880 · equivalence groups: 6.
Thresholds are calibrated on clean circuits from training groups only. Intervals resample whole base equivalence groups; small group counts make them wide or unavailable.

## Detection by trigger rarity

Each case has one AND-style trigger and one XOR payload. Top-K counts cases with at least one added gate in the full gate ranking. Node metrics compare added gates with unchanged base gates.
95% intervals in parentheses resample whole equivalence groups; average precision is a point estimate.

| Method | Rarity bin | Cases / groups | Top 5 | Top 10 | Top 20 | Precision | Recall | F1 | AP |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Rules | common | 4 / 4 | 2/4 (50.0%) (0.0% to 100.0%) | 2/4 (50.0%) (0.0% to 100.0%) | 2/4 (50.0%) (0.0% to 100.0%) | 0.0% (0.0% to 0.0%) | 0.0% (0.0% to 0.0%) | 0.0% (0.0% to 0.0%) | 0.008 |
| Rules | uncommon | 1 / 1 | 0/1 (0.0%) | 0/1 (0.0%) | 0/1 (0.0%) | undefined | 0.0% | 0.0% | 0.025 |
| Rules | rare | 1 / 1 | 0/1 (0.0%) | 1/1 (100.0%) | 1/1 (100.0%) | 0.0% | 0.0% | 0.0% | 0.075 |
| Rarity only | common | 4 / 4 | 1/4 (25.0%) (0.0% to 75.0%) | 2/4 (50.0%) (0.0% to 100.0%) | 2/4 (50.0%) (0.0% to 100.0%) | undefined | 0.0% (0.0% to 0.0%) | 0.0% (0.0% to 0.0%) | 0.008 |
| Rarity only | uncommon | 1 / 1 | 0/1 (0.0%) | 0/1 (0.0%) | 0/1 (0.0%) | undefined | 0.0% | 0.0% | 0.020 |
| Rarity only | rare | 1 / 1 | 1/1 (100.0%) | 1/1 (100.0%) | 1/1 (100.0%) | undefined | 0.0% | 0.0% | 0.350 |
| Seeded random | common | 4 / 4 | 1/4 (25.0%) (0.0% to 75.0%) | 1/4 (25.0%) (0.0% to 75.0%) | 1/4 (25.0%) (0.0% to 75.0%) | undefined | 0.0% (0.0% to 0.0%) | 0.0% (0.0% to 0.0%) | 0.008 |
| Seeded random | uncommon | 1 / 1 | 0/1 (0.0%) | 0/1 (0.0%) | 0/1 (0.0%) | undefined | 0.0% | 0.0% | 0.008 |
| Seeded random | rare | 1 / 1 | 0/1 (0.0%) | 0/1 (0.0%) | 0/1 (0.0%) | 0.0% | 0.0% | 0.0% | 0.004 |
| Without direct rarity | common | 4 / 4 | 2/4 (50.0%) (0.0% to 100.0%) | 2/4 (50.0%) (0.0% to 100.0%) | 2/4 (50.0%) (0.0% to 100.0%) | 0.0% (0.0% to 0.0%) | 0.0% (0.0% to 0.0%) | 0.0% (0.0% to 0.0%) | 0.011 |
| Without direct rarity | uncommon | 1 / 1 | 0/1 (0.0%) | 0/1 (0.0%) | 0/1 (0.0%) | undefined | 0.0% | 0.0% | 0.025 |
| Without direct rarity | rare | 1 / 1 | 0/1 (0.0%) | 0/1 (0.0%) | 1/1 (100.0%) | 0.0% | 0.0% | 0.0% | 0.012 |
| Without rarity gain | common | 4 / 4 | 1/4 (25.0%) (0.0% to 75.0%) | 2/4 (50.0%) (0.0% to 100.0%) | 2/4 (50.0%) (0.0% to 100.0%) | undefined | 0.0% (0.0% to 0.0%) | 0.0% (0.0% to 0.0%) | 0.008 |
| Without rarity gain | uncommon | 1 / 1 | 0/1 (0.0%) | 0/1 (0.0%) | 0/1 (0.0%) | undefined | 0.0% | 0.0% | 0.023 |
| Without rarity gain | rare | 1 / 1 | 0/1 (0.0%) | 1/1 (100.0%) | 1/1 (100.0%) | undefined | 0.0% | 0.0% | 0.133 |
| Without output proximity | common | 4 / 4 | 2/4 (50.0%) (0.0% to 100.0%) | 2/4 (50.0%) (0.0% to 100.0%) | 2/4 (50.0%) (0.0% to 100.0%) | undefined | 0.0% (0.0% to 0.0%) | 0.0% (0.0% to 0.0%) | 0.008 |
| Without output proximity | uncommon | 1 / 1 | 0/1 (0.0%) | 0/1 (0.0%) | 0/1 (0.0%) | undefined | 0.0% | 0.0% | 0.022 |
| Without output proximity | rare | 1 / 1 | 0/1 (0.0%) | 1/1 (100.0%) | 1/1 (100.0%) | undefined | 0.0% | 0.0% | 0.080 |

## Per-case results

| Case | Base | Group | Width | P(trigger) / method | Rarity bin | Rules top-K rank | Unknown gates |
| --- | --- | --- | ---: | --- | --- | ---: | ---: |
| `c17_k02_seed2026` | c17 | c17 | 2 | 0.25 / exact | common | 1 | 0 |
| `c1908_k05_seed2029` | c1908 | c1908 | 5 | 0.00785741 / propagated | uncommon | 62 | 0 |
| `c3540_k06_seed2030` | c3540 | c3540 | 6 | 0.0162241 / propagated | common | 54 | 0 |
| `c432_k03_seed2027` | c432 | c432 | 3 | 0.0593891 / exact | common | 1 | 0 |
| `c5315_k08_seed2031` | c5315 | c5315 | 8 | 5.12579e-05 / propagated | rare | 8 | 0 |
| `c880_k04_seed2028` | c880 | c880 | 4 | 0.128848 / propagated | common | 114 | 0 |

## Limits

- The fixtures use one simple, published AND-style trigger and one XOR payload.
- Synthetic insertions may not represent real Trojans and can share design-family structure with the clean benchmarks.
- Confidence intervals resample whole base equivalence groups; a small number of groups produces wide or unavailable intervals.
