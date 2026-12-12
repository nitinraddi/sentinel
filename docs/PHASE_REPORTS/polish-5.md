# Compare power and timing variants with grouped clean calibration

[Layer results](../../results/LAYERS.md) show no gain in top-K and only a small AP change. Rarity alone performs better on pooled AP. The Results page shows all omitted terms and evaluation-only deltas.

```
sentinel eval-layers
| Ranking | Clean alarms | Top 5 | Top 10 | Top 20 | AP |
| rules | 2/11 | 2/6 | 3/6 | 3/6 | 0.01523 |
| rarity | 2/11 | 2/6 | 3/6 | 3/6 | 0.08496 |
| combined | 2/11 | 2/6 | 3/6 | 3/6 | 0.01585 |
npm.cmd --prefix web run build
✓ built in 437ms
```
