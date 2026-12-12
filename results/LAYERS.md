# Model comparison

No independent Trojan benchmark has been evaluated.
Top-K and pooled average precision use synthetic fixtures only. These are not independent cases.
See [JSON](layers.json) for group intervals, thresholds, misses and toggle disagreements.

| Ranking | Clean alarms | Top 5 | Top 10 | Top 20 | AP |
|---|---:|---:|---:|---:|---:|
| rules | 2/11 | 2/6 | 3/6 | 3/6 | 0.01523 |
| rarity | 2/11 | 2/6 | 3/6 | 3/6 | 0.08496 |
| random | 2/11 | 1/6 | 1/6 | 1/6 | 0.00582 |
| power | 2/11 | 2/6 | 3/6 | 3/6 | 0.01563 |
| power_without_share | 2/11 | 2/6 | 3/6 | 3/6 | 0.01550 |
| power_without_dormant | 2/11 | 2/6 | 3/6 | 3/6 | 0.01557 |
| power_without_power_outlier | 2/11 | 2/6 | 3/6 | 3/6 | 0.01541 |
| combined | 2/11 | 2/6 | 3/6 | 3/6 | 0.01585 |
| combined_without_share | 2/11 | 2/6 | 3/6 | 3/6 | 0.01570 |
| combined_without_dormant | 2/11 | 2/6 | 3/6 | 3/6 | 0.01579 |
| combined_without_power_outlier | 2/11 | 2/6 | 3/6 | 3/6 | 0.01562 |
| combined_without_rare_output | 2/11 | 2/6 | 3/6 | 3/6 | 0.01586 |
| combined_without_region_delay | 2/11 | 2/6 | 3/6 | 3/6 | 0.01587 |
| combined_without_slack_outlier | 2/11 | 2/6 | 3/6 | 3/6 | 0.01562 |

Compared with rules, power changed top-10 hits by +0 and AP by +0.00040.

Compared with rules, combined changed top-10 hits by +0 and AP by +0.00062.

Small fixture counts limit inference. There is no independent evidence of improvement.

## ground-truth comparison (evaluation mode only)

Relative units, model estimate, not measured power

| Fixture | Dynamic change | Leakage change | Total change | Planted total | Clean region range | change above range? |
|---|---:|---:|---:|---:|---:|---|
| c17_k02_seed2026 | 1.329 | 2.700 | 4.029 | 3.931 | 8.171 | False |
| c1908_k05_seed2029 | 1.403 | 6.000 | 7.403 | 6.996 | 8.171 | False |
| c3540_k06_seed2030 | 3.139 | 7.100 | 10.239 | 9.812 | 8.171 | True |
| c432_k03_seed2027 | 1.524 | 3.800 | 5.324 | 5.184 | 8.171 | False |
| c5315_k08_seed2031 | 1.533 | 9.300 | 10.833 | 10.234 | 8.171 | True |
| c880_k04_seed2028 | 2.319 | 4.900 | 7.219 | 6.979 | 8.171 | False |

Relative timing estimates

| Fixture | Critical change | Output arrival changes | Planted delay | Clean delay range | Planted above range? |
|---|---:|---|---:|---:|---|
| c17_k02_seed2026 | 1.05 | 22 +1.05 | 2.05 | 2.20 | False |
| c1908_k05_seed2029 | 0.00 | 2762 +5.35 | 5.25 | 2.20 | True |
| c3540_k06_seed2030 | 0.00 | 5047 +0.05, 5192 +0.00, 5231 +0.00, 5360 +0.00, 5361 +0.00 | 6.30 | 2.20 | True |
| c432_k03_seed2027 | 0.10 | 421 +1.05, 430 +0.10, 431 +0.10, 432 +0.10 | 3.30 | 2.20 | True |
| c5315_k08_seed2031 | 0.00 | 6716 +15.85, 7703 +10.00 | 8.40 | 2.20 | True |
| c880_k04_seed2028 | 9.55 | 768 +24.35 | 4.20 | 2.20 | True |
