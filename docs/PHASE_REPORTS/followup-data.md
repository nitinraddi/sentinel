# Follow-up · Independent evaluation data

The Trust-Hub benchmark publication confirms the provenance of the research collection. The source search was limited to publication metadata and standalone derived feature tables. Importing and redistributing Trojan implementation files was skipped within the agreed project scope. The later automated activation search and internal forcing check was also skipped. Structural reachability and explicit-vector verification remain available for circuit review. [Trust-Hub benchmark publication](https://doi.org/10.1007/s41635-017-0001-6)

The HT-Pred authors publish a standalone CSV. Inspection identified circuit-level rows and a `Label` column, with no gate-level IDs or labels. It cannot score whether SENTINEL localized an independently identified gate. The teaching-lab feature table is generated from synthetic data. Neither was included in the evaluation. [HT-Pred publication](https://link.springer.com/article/10.1007/s10836-025-06185-3) · [HT-Pred release](https://github.com/AkshatRastogi-1nC0re/HTPRED) · [Teaching-lab data provenance](https://github.com/aalbata/hardware-trojan-ml-lab#about-the-dataset)

No compatible independent gate-level data release was verified. To continue the real-benchmark evaluation, supply a permitted, non-reconstructible gate feature or blind-score table covering every gate eligible for ranking, plus an independent label table. The two tables need a shared case ID and opaque gate ID. The label table should distinguish confirmed positive, confirmed negative, and unknown. Attach a case manifest with base circuit, equivalence group, source URL, version, SHA-256, and usage terms. Family and probability annotations are needed for family holdouts and rarity-bin analysis. Synthetic positive fixtures are evaluated separately; no independent positive detection results or supervised models were produced.

## Proposed file handoff

The supported feature-table intake uses `data/external/cases.csv`, `data/external/gates.csv`, and `data/external/labels.csv`, alongside the separate checksum-bound BENCH review path. See the [table contract](../EVALUATION.md#independent-gate-level-feature-tables).

The inspected HT-Pred release file was `short_csv_latest_11-10-21.csv` with SHA-256 `36a7f4bebb882894a6226fb64a35f4dcfe4f375a03396ec71bbae943e5d53714`. Its header identifies records with `Circuit Name` and `Label`. [Author-published CSV](https://github.com/AkshatRastogi-1nC0re/HTPRED/blob/main/short_csv_latest_11-10-21.csv)

The handoff is now supported by `sentinel dataset --external-dir data/external` and `sentinel eval --all --external-dir data/external`. See the [table contract](../EVALUATION.md#independent-gate-level-feature-tables) for required columns. No compatible inputs are bundled.


## Step 1 recheck: source and access status (2026-12-12)

I rechecked the public source before requesting any files. The Trust-Hub publication describes a collection with multiple abstraction levels and says individual benchmark documentation can specify trigger probability, Trojan effect, trigger patterns, and a gate-level implementation snippet. That establishes a useful source of candidate cases, but it does not identify which current downloadable cases are combinational, provide their present file hashes, or state a redistribution license. [Trust-Hub publication](https://doi.org/10.1007/s41635-017-0001-6)

A public third-party archive now points to Trust-Hub's chip-level collection. Its release is `v1.0.0`, dated 2026-07-02, and describes preserving original downloads and directory structure. The repository root listing does not show a license file, and the release assets could not be inspected from this environment. I did not copy or redistribute the archived netlists. The official Trust-Hub page is a client-rendered route that returned no case index through the available browser reader; a direct shell request to the host failed during connection. [Archive repository](https://github.com/HammerSecurity-Lab/trusthub-chip-level-trojan-benchmarks), [v1.0.0 release](https://github.com/HammerSecurity-Lab/trusthub-chip-level-trojan-benchmarks/releases/tag/v1.0.0), [official chip-level source page](https://trust-hub.org/#/benchmarks/chip-level-trojan).

The archive candidate is not yet a verified evaluation dataset: its individual file list, per-case published descriptions, exact netlist bytes and SHA-256 values, conversion-preserving gate IDs, and applicable usage terms remain unknown. No cases were imported, so no independent detection metrics were produced. This is a data-access and provenance block, not evidence that the detector succeeds or fails on independent cases.

### Earlier feature-table handoff (optional legacy path; direct netlist path preferred)

Place these three UTF-8 CSV files in `data/external/`:

```text
data/external/cases.csv
  case_id,base_circuit,equivalence_group,gate_count,source_url,version,source_sha256,usage_terms

data/external/gates.csv
  case_id,gate_id,minority_probability,rarity_gain_bits,distance_to_output

data/external/labels.csv
  case_id,gate_id,label,gates_sha256
```

Use one `cases.csv` row per independently published Trojan netlist. `source_sha256` must identify the exact source netlist used to derive the features; `usage_terms` must state the source's actual permission/terms, or say that permission is unresolved (unresolved cases cannot be treated as cleared for redistribution). Include one `gates.csv` row for every gate eligible for ranking, using stable opaque gate IDs and the documented passive features. `labels.csv` may contain only source-supported annotations; use `unknown` for unlisted gates. Each label row's `gates_sha256` must equal the SHA-256 of the exact `gates.csv` bytes. Include known negatives if the source supports them; with positives and unknowns only, precision may be undefined. Keep all variants of the same base in one `equivalence_group`, including c499/c1355 where applicable. Then run `sentinel dataset --external-dir data/external` and `sentinel eval --all --external-dir data/external`.


## Later steering: compute features from source netlists

The requested intake has been changed: the feature-table handoff above is retained as a separate legacy option, while the direct-netlist path accepts original `.bench` or supported structural `.v` files and computes all SENTINEL features internally. It uses `cases.csv` only for source, version, usage, description, and group metadata; the only annotation input is `labels.csv`. The parser rejects unsupported hierarchy, sequential logic, constants, and unmapped technology cells rather than inferring a function. Labels can mark source-confirmed gates positive or unknown; all unlisted gates are unknown.

The exact layout is `data/external/netlists/<case_id>.bench` (or `.v`), `data/external/cases.csv`, and `data/external/labels.csv`. The two CSV headers and commands are documented under [direct gate-level netlists](../EVALUATION.md#direct-gate-level-netlists). Source files, labels, and group metadata have not yet been supplied, so no independent case counts or detection results are available.
