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
