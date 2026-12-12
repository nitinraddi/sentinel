# Follow-up · Scalability

`sentinel profile` measures parsing, packed simulation, probability sampling, and rule ranking across the checksum-verified clean suite. Timing and memory collection run separately. Each output records the workload configuration, environment, circuit checksum, measurement timestamp, and source commit.

| Command | Outcome |
| --- | --- |
| `python -m pytest -q -p no:cacheprovider` | Passed, including the profile smoke test. |
| `sentinel profile` | Generated the [measurements](../../results/scalability.json) and [scalability chart](../../results/scalability.svg). |

The rule ranking includes feature extraction and probability calculations. Its measurements therefore include work also represented in other chart lines. The largest circuit is identified by gate count in the data. The automated review check from Step 4 was skipped and has no timing results.
