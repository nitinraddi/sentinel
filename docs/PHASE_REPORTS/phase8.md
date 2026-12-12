# Phase 8 · Documentation and audit

Updated the [README](../../README.md), [architecture](../ARCHITECTURE.md), [threat model](../THREAT_MODEL.md), [limitations](../LIMITATIONS.md), [glossary](../GLOSSARY.md), [demo walkthrough](../DEMO_SCRIPT.md), and [judge Q&A](../JUDGE_QA.md).

The results view loads evaluation and profiling data from persisted JSON and figures. Live circuit numbers come from the selected clean benchmark’s analysis response, and cached numbers come from the timestamped replay file. The walkthrough and Q&A point to the underlying artifacts for results. Time limits, route limits, input sizes, and other test settings are recorded as configuration or explained as method choices.

Checked local Markdown links and scanned documentation and frontend text for unreferenced numerical result claims. The demo is ready for the clean-circuit investigation workflow. Confirmed-positive localization and supervised performance still depend on the [independent annotation handoff](followup-data.md#proposed-file-handoff).

## Later update: synthetic results in the dashboard

The Results page now reads `results/synthetic-evaluation.json` through the same saved-results API and shows top-K hits, group intervals, threshold precision/recall/F1, average precision, and the case/group counts in a separate synthetic-fixture panel. The page and [limitations](../LIMITATIONS.md) distinguish these exploratory fixtures from independent Trojan benchmarks. `npm run build` completed successfully, and a local request confirmed the app served the rebuilt bundle plus the six-case synthetic results payload.
