import pytest

from sentinel.benchmarks import DATA_DIR, audit_benchmarks, catalog
from sentinel.netlist import NetlistError, NetlistGraph, load_bench, parse_bench, write_bench


def test_audit_all_benchmarks_and_equivalence():
    records = audit_benchmarks()["circuits"]
    assert records.keys() == catalog()["circuits"].keys()
    assert records["c499"]["equivalence_group"] == records["c1355"]["equivalence_group"]


@pytest.mark.parametrize("name", catalog()["circuits"])
def test_round_trip(name):
    original = load_bench(DATA_DIR / f"{name}.bench")
    assert parse_bench(write_bench(original), name=name) == original


def test_graph_handles_unordered_gates_comments_and_buffer_alias():
    circuit = parse_bench("  input ( a ) # input\ninput(b)\noutput(z)\nz=buf(next) // output\nnext = and(a,b,a)\n")
    graph = NetlistGraph(circuit)
    assert graph.order == ("a", "b", "next", "z")
    assert graph.levels == {"a": 0, "b": 0, "next": 1, "z": 2}
    assert graph.fan_in["next"] == ("a", "b")
    assert graph.ancestors("z") == {"z", "next", "a", "b"}
    assert graph.descendants("a") == {"a", "next", "z"}


@pytest.mark.parametrize(
    ("body", "error"),
    [
        ("z=NOT(x)", "undriven net"),
        ("y=NOT(a)", "undriven output"),
        ("z=AND(a,a)\nz=OR(a,a)", "duplicate driver"),
        ("a=NOT(z)\nz=NOT(a)", "duplicate driver"),
        ("z=NOT(y)\ny=NOT(z)", "cycle"),
        ("z=BUFF(a,a)", "needs one input"),
        ("z=AND(a)", "needs at least two inputs"),
        ("z=DFF(a)", "unsupported gate"),
        ("z=AND(a,)", "invalid gate input"),
        ("z NOT(a)", "invalid BENCH statement"),
        ("INPUT(a)\nz=NOT(a)", "duplicate primary input"),
        ("OUTPUT(z)\nz=NOT(a)", "duplicate primary output"),
    ],
)
def test_invalid_netlists(body, error):
    with pytest.raises(NetlistError, match=error):
        parse_bench(f"INPUT(a)\nOUTPUT(z)\n{body}")

