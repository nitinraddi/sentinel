# Glossary

| Term | Meaning |
| --- | --- |
| Gate-level netlist | The gates in a circuit and the nets connecting them. |
| Net | A named signal, such as the output of a gate. |
| Primary input and output | A signal entering or leaving the circuit at its external boundary. |
| Combinational | Logic whose present output depends on the present inputs. |
| Fan-in and fan-out | Inputs to a gate and the gates that consume a net. |
| Fan-in cone | The upstream logic that can affect a selected net. |
| Reconvergence | Two paths branch from shared logic and later meet at another gate. |
| Minority state | The signal value estimated to occur less often under the input model. |
| Packed simulation | Simulating several input assignments at once by placing each one in a separate bit position. |
| Rule score | A review priority computed from documented signal and graph features. |
| Equivalence group | Related circuit designs that must travel together through training and test splits. |
| Cutoff | The score a gate must exceed to generate an alarm in evaluation. |
| Reviewed gate | A gate identified by an independent annotation. Unannotated gates in partial reviews remain unknown. |
| Toggle rate | Fraction of consecutive inputs that change a signal. |
| Dynamic power proxy | Estimated switching cost using the number of gates a signal drives. |
| Leakage proxy | Assumed cost of keeping a gate powered while quiet. |
| Region | Shortlisted gates connected by circuit wires. |
| Critical path | The route from input to output with the largest modeled delay. |
| Slack | Time a signal can be delayed before it misses the model's output deadline. |
| Outlier | A gate far from the typical values in its own circuit. |
| Top-K hit | At least one known added gate appears among the first K reviewed gates. |
| Average precision | A summary of how early known positives appear in a ranked list. Higher is better. |
| Ablation | Repeat the comparison with one feature removed to see how it affects the result. |
