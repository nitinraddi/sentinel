# Three-minute walkthrough

Start `sentinel demo --port 8017` and open `http://127.0.0.1:8017`. The prepared checkout works offline.

**First minute.** In Work, open the circuit map for c17. Select net 11 from Ranked gates. Show the probability method and explain why a clean gate can rank highly. In the region panel compare rarity, relative power share, slack and reachable outputs. Emphasize that a structural route alone cannot prove a change at an output.

**Second minute.** Open Vector evidence and compare the all-zero-inputs row across both simulators. Select c7552, which refreshes automatically. Use Fit view to show the shortlist. Switch to Cached replay and point out the timestamp. Both [recordings](../results/demo-cache.json) come from real runs.

**Final minute.** Open Results. Show the [clean cutoffs](../results/REPORT.md) and [layer comparison](../results/layers.json). Rules and combined each reached the top 10 in 3 of 6 synthetic cases. Neither flagged any of the 28 added gates at the cutoff. There are no independent Trojan results. End with the scalability chart and distinguish measured software time from estimated circuit delays.

**Fallback.** If live analysis fails, choose Cached replay. If the server is unavailable, open [the self-contained c17 report](../results/report-c17.html) directly.
