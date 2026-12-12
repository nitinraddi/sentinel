# Phase 6 · Local dashboard and offline demo

Built the FastAPI and React/Cytoscape dashboard with bounded subgraphs, gate reasons, probability methods, saved explicit-vector evidence, clean evaluation, and scalability results. Request validation rejects label fields on the analysis endpoint. The cache contains dated analyses of the supported clean demo circuits. The [c17 standalone report](../../results/report-c17.html) works directly in a browser.

| Command | Verified outcome |
| --- | --- |
| `python -m pytest -q -p no:cacheprovider` | Passed, including API, graph bounds, cached data, and static report tests. |
| `npm run build` in `web/` | Built the local asset bundle. |
| `npm test` in `web/` against a Git archive | Live analysis, graph selection, cached replay, saved results, and offline HTML passed. |

The headless test blocked live analysis before replay, disallowed external page requests, and disabled browser networking before opening the standalone report. The archive test used locally installed Python dependencies and browser test tooling. The dashboard uses recorded explicit-vector evidence. The automated review check from the follow-up prompt was skipped as documented in the [data review](followup-data.md).
