# Netlist

`sentinel.netlist` accepts combinational BENCH files. It validates drivers and dependencies, builds fan-in and fan-out indexes, and writes the circuit back as BENCH. `sentinel.schemas.Circuit` is the versioned representation shared across commands.

## Key idea

A gate can run once each distinct upstream net is ready. The graph starts from primary inputs, then releases dependent gates in order. Multiple pins may name the same net. The graph counts one dependency while the gate keeps every pin for simulation.

## c17 worked example

In `data/iscas85/c17.bench`, `16 = NAND(2, 11)` depends on primary input `2` and the output of gate `11`. The fan-in cone of net `16` reaches primary inputs `2`, `3`, and `6`. Run `python -m sentinel.cli benchmarks` to check that the circuit survives a write/read round trip.

## How to explain this to a judge

We translate wire names into a dependency graph. We check that each signal has a driver and that the dependencies can be ordered. The simulator can then evaluate the circuit from the inputs forward.
