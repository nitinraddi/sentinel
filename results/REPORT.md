# SENTINEL evaluation

The training-group alarm target was 20.0%.
Each threshold was recalibrated with the held-out group excluded. The intervals resample whole held-out groups.

[Source measurements](evaluation.json) · [Clean alarm chart](clean-false-alarms.svg)

## Clean benchmarks

| Method | Alarmed clean circuits | Circuit alarm fraction (95% interval) | Mean flagged gates per circuit (95% interval) | Circuits with cutoff at score ceiling |
| --- | ---: | ---: | ---: | ---: |
| Rules | 2/11 | 18.2% (0.0% to 45.5%) | 0.73 (0.00 to 2.20) | 9 |
| Rarity only | 2/11 | 18.2% (0.0% to 45.5%) | 2.82 (0.00 to 8.70) | 0 |
| Seeded random | 2/11 | 18.2% (0.0% to 45.5%) | 0.18 (0.00 to 0.45) | 0 |
| Rules without direct rarity | 2/11 | 18.2% (0.0% to 45.5%) | 0.91 (0.00 to 2.80) | 9 |
| Rules without rarity gain | 0/11 | 0.0% (0.0% to 0.0%) | 0.00 (0.00 to 0.00) | 11 |
| Rules without output proximity | 0/11 | 0.0% (0.0% to 0.0%) | 0.00 (0.00 to 0.00) | 11 |

## Rules on each clean circuit

An alarm requires a score strictly greater than the cutoff. A cutoff at the score ceiling disables alarms for that fold.

| Circuit | Held-out group | Gate score cutoff | Flagged gates | Gates tied at cutoff | Gates scored |
| --- | --- | ---: | ---: | ---: | ---: |
| c17 | c17 | 1.000000 | 0 | 0 | 6 |
| c1908 | c1908 | 1.000000 | 0 | 0 | 880 |
| c2670 | c2670 | 1.000000 | 0 | 0 | 1193 |
| c3540 | c3540 | 0.925000 | 1 | 0 | 1669 |
| c432 | c432 | 1.000000 | 0 | 0 | 160 |
| c1355 | c499-c1355 | 1.000000 | 0 | 0 | 546 |
| c499 | c499-c1355 | 1.000000 | 0 | 0 | 202 |
| c5315 | c5315 | 0.925000 | 7 | 0 | 2307 |
| c6288 | c6288 | 1.000000 | 0 | 0 | 2416 |
| c7552 | c7552 | 1.000000 | 0 | 0 | 3512 |
| c880 | c880 | 1.000000 | 0 | 0 | 383 |

## Independent review overlap

Not run. This evaluation contains no independently reviewed circuits.

See [project status](../docs/STATUS.md) and the separate [power and timing comparison](LAYERS.md) on synthetic fixtures.

## Not run

- **Node precision recall f1 ap.** Requires adjudicated positive cases and gate labels.
- **Trojan top k.** Requires independent confirmed-positive circuits.
- **Pr curves.** No gate-level precision–recall curve was generated.
- **Trigger family holdouts and stealth curve.** Requires confirmed cases with family and probability annotations.
- **Supervised baselines.** Random Forest and logistic regression require suitable training labels and enough independent groups.
- **Generator bias.** Synthetic variants are reported separately; one simple insertion pattern cannot characterize or rule out generator bias.
- **External benchmarks.** No independently annotated external gate features were evaluated.

See [evaluation methods and limitations](../docs/EVALUATION.md).
