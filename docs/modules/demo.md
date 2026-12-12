# Local demo

`sentinel demo` starts a loopback FastAPI server for the React dashboard. The app lists circuits at `/api/circuits`, submits a circuit name and optional shortlist length to `/api/analyse`, and reads stored evaluation and profile data through `/api/results`. `/api/circuits/{name}/evidence` returns any saved explicit-vector evidence for the same circuit checksum.

## Key idea

The server constructs a short graph from the highest-ranked gates and their immediate neighbors. The browser displays the result with Cytoscape and keeps the detailed ranking available as a keyboard-accessible table. The server also serves dated replay records from `results/demo-cache.json` and bundles all required browser assets in the checkout. The Results view reads saved reports from disk. If live c17 fails, the browser opens the cached recording and identifies it.

## c17 worked example

Use **Work** to select c17 and inspect a ranked NAND gate. Compare its exact probability with its sampled cross-check. Open the c17 evidence table to see each input assignment and both output maps. The same review is available in the [static report](../../results/report-c17.html).

## Rebuild and test

Run `npm ci` then `npm run build` in `web/` when changing the frontend. The checked-in bundle makes those commands optional for running the demo from a checkout. To exercise the full browser path, run `npm test` in `web/` after installing the Python `demo` extra and preparing `sentinel cache-demo` and `sentinel report c17`. The test uses a locally installed Edge browser by default. Set `SENTINEL_BROWSER=chrome` for Chrome or `SENTINEL_PYTHON` for a specific Python interpreter.

## How to explain this to a judge

The dashboard shows which gates to investigate, why the ranker picked them, and what the existing functional checks observed. Cached mode replays a dated result. The static report can be shown even if the demo server is unavailable.
