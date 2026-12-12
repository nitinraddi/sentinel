import pytest

from sentinel.benchmarks import DATA_DIR
from sentinel.cli import load_detector_config
from sentinel.detect import analyse
from sentinel.netlist import NetlistGraph, load_bench, parse_bench


def test_c17_hand_calculation():
    timing = analyse(load_bench(DATA_DIR / "c17.bench"), load_detector_config(None)).timing
    rows = timing["nets"]
    assert [rows[n]["arrival"] for n in ("10", "11", "16", "19", "22", "23")] == [1.05, 1.1, 2.2, 2.15, 3.2, 3.2]
    assert rows["10"]["required"] == 2.2
    assert rows["19"]["slack"] == .05
    assert timing["regions"][0]["added_delay"] == pytest.approx(3.2)
    assert int(timing["near_paths"]) == 6


@pytest.mark.parametrize("circuit", [
    load_bench(DATA_DIR / "c17.bench"),
    parse_bench("INPUT(a)\nINPUT(b)\nOUTPUT(z)\nOUTPUT(x)\nx=AND(a,b)\nz=OR(x,b)\nd=NOT(b)"),
])
def test_longest_and_near_paths_by_enumeration(circuit):
    timing = analyse(circuit, load_detector_config(None)).timing
    graph = NetlistGraph(circuit)
    rows = timing["nets"]

    def paths(n):
        if n in circuit.inputs:
            yield 0
        for p in graph.fan_in[n]:
            for length in paths(p):
                yield length + rows[n]["delay"]

    lengths = [v for n in circuit.outputs for v in paths(n)]
    assert timing["critical_delay"] == pytest.approx(max(lengths))
    assert sum(rows[n]["delay"] for n in timing["critical_path"]) == pytest.approx(max(lengths))
    assert int(timing["near_paths"]) == sum(v >= .95 * max(lengths) for v in lengths)
    assert all(r["slack"] is None or r["slack"] >= 0 for r in rows.values())
    if "d" in rows:
        assert rows["d"]["slack"] is None
