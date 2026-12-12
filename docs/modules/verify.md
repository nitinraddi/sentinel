# Functional verification

`sentinel.verify` checks a combinational circuit using explicit primary-input vectors. Each vector can include expected values for selected primary outputs. It produces versioned evidence with both simulator outputs and a status for each case.

## Key idea

The scalar implementation evaluates one vector gate by gate. The packed implementation handles many vectors in parallel. The verifier compares the primary outputs from the two implementations before assessing expectations. Agreement between simulators is a cross-check of the software’s execution. The expected values provide the specification for each case.

## c17 worked example

```text
sentinel verify c17 --vectors data/checks/c17-vectors.json --output results/verification-c17.json
```

Open `all-zero-inputs` in the [c17 evidence](../../results/verification-c17.json). The NAND gates driving `10`, `11`, `16`, and `19` each produce `1` for this input. The two output NAND gates each receive two ones, so the expected values for outputs `22` and `23` are zero. The result records the assertion and the final values from each simulator.

## Write a vector suite

Use the BENCH file’s stem as `circuit_id`. Give each case a unique ID and a map with an integer `0` or `1` for every primary input. Supply `expected_outputs` for the outputs you want to check. Omit that field to record a plain observation. The [vector schema](../schemas/vector-suite.schema.json) and [c17 suite](../../data/checks/c17-vectors.json) show the file format.

| Case status | Meaning |
| --- | --- |
| `passed` | Both simulators agreed and every asserted output matched its expected value. |
| `output_mismatch` | Both simulators agreed and at least one asserted output differed. |
| `observed` | Both simulators agreed and the vector supplied no assertions. |
| `simulator_disagreement` | The simulators reported different primary output values. Both results are preserved and the expectations remain unresolved. |

The CLI returns exit code `0` for passing assertions and observations, `1` for output mismatches, and `2` for simulator disagreement or invalid inputs. An optional output file contains the [evidence contract](../schemas/evidence.schema.json) under `evidence` along with source checksums and run metadata.

## How to explain this to a judge

For each given vector, we can show the expected primary outputs, two independently evaluated output maps, and any discrepancies. A passing suite establishes behavior on the vectors and outputs it covers. Generalizing beyond that coverage requires additional evidence.
