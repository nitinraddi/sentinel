# Scalability

Run `sentinel profile` to regenerate the [measurements](../../results/scalability.json) and the [chart](../../results/scalability.svg). The default uses every checksum-verified clean benchmark. Use `--circuit c17` for a shorter run.

## Key idea

For each workload, the profiler does a warm-up, then records each wall-time repetition and its median. It measures peak tracked allocations in a separate invocation with Python’s `tracemalloc`, so allocation tracing does not inflate the timings. The reported peak includes Python allocations and allocations registered with Python’s tracer. It covers the workload only and does not measure total process memory.

| Workload | Timed operation |
| --- | --- |
| Parse and validate | Parse an already-read BENCH file and check its graph. |
| Packed gate evaluation | Evaluate the prepared, seeded packed inputs. Input generation and probability counting are outside this stage. |
| Probability sampling | Generate seeded vectors, evaluate packed gates, and compute per-net frequencies. |
| Full review | Graph construction, features, ranking, power and timing. |
| Power model | Packed switching, relative estimates and region aggregation using prepared features and regions. |
| Static timing | Arrival, slack, path counts and region delays using prepared features and regions. |

## c17 worked example

Find the c17 row in the [measurements](../../results/scalability.json). Parsing and packed evaluation record separate times because one checks the netlist while the other runs an already prepared graph. Compare both rows with the larger c7552 workload to see which cost grows fastest.
