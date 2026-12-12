# Architecture

```mermaid
flowchart TD
    Input[BENCH or structural Verilog] --> Parse[Parse and validate]
    Parse --> Sim[Packed simulation]
    Parse --> Structure[Connectivity and cones]
    Sim --> Prob[Signal probabilities]
    Prob --> Rank[Original rule scoring and regions]
    Structure --> Rank
    Sim --> Power[Relative power]
    Rank --> Power
    Rank --> Timing[Static timing]
    Prob --> Timing
    Power --> Review[Combined review and HTML]
    Timing --> Review
    Rank --> Review
    Power --> Variant[Experimental scoring]
    Timing --> Variant
    Rank --> Variant
    Variant --> Cal[Calibration on clean training groups]
    Rank --> Cal
    Cal --> Eval[Held-out evaluation]
    Labels[Separate annotations and paired bases] --> Eval
    Eval --> Results[Saved reports and Results page]
    Sim --> Verify[Scalar and packed vector checks]
    Verify --> Review
```

`netlist` validates drivers and dependencies. `sim` computes gate values and probability estimates. `detect` accepts an observed circuit and detector settings and produces a ranking. `eval` holds out related groups and keeps annotations in the evaluation layer. `verify` checks supplied vectors with both simulators. The FastAPI app reads the clean catalog, runs analysis, and serves the recorded results and packaged frontend. The static report renders the same analysis and evidence without a server.

The [module documentation](modules) gives worked examples on c17. The [demo implementation notes](modules/demo.md) describe the API and frontend build.
