# Threat model

SENTINEL supports pre-silicon review of a combinational gate-level digital design from an untrusted source. A reviewer might flag a rare internal signal, explain why the rule ranker prioritized it, and inspect what outputs are structurally reachable. A clean reference design is optional for the review workflow. The verifier can check expected outputs specified by the reviewer for explicit primary-input vectors.

The detector accepts one circuit and configuration. Evaluation annotations live in a separate layer. The local demo works on the checksum-verified clean benchmark catalog. Test vectors, netlist bytes, and saved results carry provenance so a reviewer can identify which evidence applies to which circuit.

The project treats suspicious structure as grounds for investigation. Establishing intent, assurance for untested input workloads, and physical chip properties require independent evidence. See [limitations](LIMITATIONS.md).
