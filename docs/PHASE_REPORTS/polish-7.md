# Export combined offline reports and document measured limitations

Standalone reports support catalog names and local BENCH or supported structural Verilog. Work automatically replays a timestamped run when live c17 fails. The [status page](../STATUS.md) distinguishes evaluation evidence from model assumptions. The combined ranking did not improve top-K. The setup command downloaded the missing inputs and rebuilt the fixtures in a separate local clone using the existing Python environment.

```
python -m sentinel.prepare
Verified local benchmark and synthetic fixture checksums.
sentinel eval --all
Evaluated 11 circuits in 10 folds. Wrote results\REPORT.md.
sentinel report c17
Wrote results\report-c17.html.
python -m pytest -q --tb=short
111 passed in 13.30s
npm.cmd --prefix web test
Live analysis, graph selection, cached replay, saved results, and offline HTML passed.
```
