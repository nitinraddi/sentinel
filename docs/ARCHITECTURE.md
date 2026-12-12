# Architecture

```mermaid
flowchart LR
    Bench[Clean BENCH input] --> Check[Netlist validation]
    Check --> Sim[Scalar and packed simulation]
    Check --> Rank[Blind review ranking]
    Sim --> Rank
    Vectors[Supplied input vectors] --> Verify[Explicit-vector verification]
    Sim --> Verify
    Rank --> Eval[Grouped evaluation]
    Reviews[Independent review annotations] --> Eval
    Eval --> Files[Saved results]
    Verify --> Files
    Rank --> Demo[Local review interface]
    Files --> Demo
    Demo --> Offline[Standalone HTML report]
```

`netlist` validates drivers and dependencies. `sim` computes gate values and probability estimates. `detect` accepts an observed circuit and detector settings and produces a ranking. `eval` holds out related groups and keeps annotations in the evaluation layer. `verify` checks supplied vectors with both simulators. The FastAPI app reads the clean catalog, runs analysis, and serves the recorded results and packaged frontend. The static report renders the same analysis and evidence without a server.

The [module documentation](modules) gives worked examples on c17. The [demo implementation notes](modules/demo.md) describe the API and frontend build.
