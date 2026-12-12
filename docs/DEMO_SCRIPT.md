# Three-minute walkthrough

Start `sentinel demo` from the checkout and open `http://127.0.0.1:8000`. The initial page opens **Analysis** with c17.

1. In **Ranked gates**, click **11**. Point out its reason, probability method, and place in the shortlisted subgraph. Explain that this is a known clean circuit and that an interesting signal still deserves context.
2. Scroll to **Verification evidence**. Point to the row for **all-zero-inputs** and compare the expected outputs with the scalar and packed results. The row shows an explicit functional check.
3. Select **c7552** under **Circuit**, then click **Run analysis**. Show the limited graph and a gate with a propagated estimate. **Fit view** resets the graph framing.
4. Click **Results**. Show the clean alarm table, the score-ceiling column, and the scalability chart. Say that this run measures clean alarms and that confirmed-positive performance remains unmeasured.
5. Return to **Analysis**, open **Mode**, and select **Cached replay**. Point to the recording timestamp. Choose **c17** and click **Replay circuit** to repeat the review from disk.

**Offline fallback.** Open [results/report-c17.html](../results/report-c17.html) in a browser. The file contains the ranking, verification evidence, clean evaluation summary, and limits. It works without the local server or a package install. `sentinel report c17` regenerates it when Python is available.
