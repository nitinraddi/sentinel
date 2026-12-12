# Follow-up · Independent evaluation data

The Trust-Hub benchmark publication confirms the provenance of the research collection. The source search was limited to publication metadata and standalone derived feature tables. Importing and redistributing Trojan implementation files was skipped within the agreed project scope. The later automated activation search and internal forcing check was also skipped. Structural reachability and explicit-vector verification remain available for circuit review. [Trust-Hub benchmark publication](https://doi.org/10.1007/s41635-017-0001-6)

The HT-Pred authors publish a standalone CSV. Inspection identified circuit-level rows and a `Label` column, with no gate-level IDs or labels. It cannot score whether SENTINEL localized an independently identified gate. The teaching-lab feature table is generated from synthetic data. Neither was included in the evaluation. [HT-Pred publication](https://link.springer.com/article/10.1007/s10836-025-06185-3) · [HT-Pred release](https://github.com/AkshatRastogi-1nC0re/HTPRED) · [Teaching-lab data provenance](https://github.com/aalbata/hardware-trojan-ml-lab#about-the-dataset)

No compatible gate-level data release was verified. To continue the confirmed-positive evaluation, supply a permitted, non-reconstructible gate feature or blind-score table covering every gate eligible for ranking, plus an independent label table. The two tables need a shared case ID and opaque gate ID. The label table should distinguish confirmed positive, confirmed negative, and unknown. Attach a case manifest with base circuit, equivalence group, source URL, version, SHA-256, and usage terms. Family and probability annotations are needed for family holdouts and rarity-bin analysis. No confirmed-positive detection results or supervised models were produced.

## Proposed file handoff

When compatible data is available, place the case manifest in `data/external/cases.csv`, the per-gate data in `data/external/gates.csv`, and independent annotations in `data/external/labels.csv`. This is a handoff layout for a future import, since the current evaluator consumes checksum-bound BENCH reviews.

The inspected HT-Pred release file was `short_csv_latest_11-10-21.csv` with SHA-256 `36a7f4bebb882894a6226fb64a35f4dcfe4f375a03396ec71bbae943e5d53714`. Its header identifies records with `Circuit Name` and `Label`. [Author-published CSV](https://github.com/AkshatRastogi-1nC0re/HTPRED/blob/main/short_csv_latest_11-10-21.csv)

The handoff is now supported by `sentinel dataset --external-dir data/external` and `sentinel eval --all --external-dir data/external`. See the [table contract](../EVALUATION.md#independent-gate-level-feature-tables) for required columns. No compatible inputs are bundled.
