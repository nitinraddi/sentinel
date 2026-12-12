# Estimate switching and relative power and evaluate fixed power terms

The packed estimate agrees with the c17 formula within the configured tolerance. Existing detector import and sidecar checks cover the new module. Power did not improve top-K. Rarity alone achieved higher AP. Two fixture deltas exceeded the observed clean region spread. See [model comparison](../../results/LAYERS.md).

```
python -m pytest -q --tb=short tests/test_power.py tests/test_detect.py
10 passed in 2.70s
sentinel eval-layers
| Ranking | Clean alarms | Top 5 | Top 10 | Top 20 | AP |
| rules | 2/11 | 2/6 | 3/6 | 3/6 | 0.01523 |
| power | 2/11 | 2/6 | 3/6 | 3/6 | 0.01563 |
```
