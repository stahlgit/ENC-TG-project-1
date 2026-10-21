from __future__ import annotations

import pytest
from conftest import make_graph


@pytest.mark.parametrize(
    ("nodes", "edges", "node", "successors", "predecessors", "neighbours"),
    [
        # Isolated node.
        ("A", [], "A", set(), set(), set()),
        ("AB", ["A>B"], "A", {"B"}, set(), {"B"}),
        ("AB", ["A>B"], "B", set(), {"A"}, {"A"}),
        # An undirected edge goes both ways.
        ("AB", ["A-B"], "A", {"B"}, {"B"}, {"B"}),
        ("AB", ["A-B"], "B", {"A"}, {"A"}, {"A"}),
        # Parallel edges and opposite edges don't repeat a node.
        ("AB", ["A>B", "A>B"], "A", {"B"}, set(), {"B"}),
        ("AB", ["A>B", "B>A"], "A", {"B"}, {"B"}, {"B"}),
        # A loop makes the node its own neighbour.
        ("A", ["A-A"], "A", {"A"}, {"A"}, {"A"}),
        ("A", ["A>A"], "A", {"A"}, {"A"}, {"A"}),
        ("ABCD", ["A>B", "C>A", "A-D"], "A", {"B", "D"}, {"C", "D"}, {"B", "C", "D"}),
    ],
)
def test_adjacent_nodes(nodes, edges, node, successors, predecessors, neighbours):
    n = make_graph(nodes, *edges).nodes[node]
    assert n.successors == successors
    assert n.predecessors == predecessors
    assert n.neighbours == neighbours


@pytest.mark.parametrize(
    ("nodes", "edges", "node", "out_degree", "in_degree", "degree"),
    [
        ("A", [], "A", 0, 0, 0),
        ("AB", ["A>B"], "A", 1, 0, 1),
        ("AB", ["A>B"], "B", 0, 1, 1),
        # An undirected edge is in both lists but counts once towards the degree.
        ("AB", ["A-B"], "A", 1, 1, 1),
        # Degrees count edges, not neighbours.
        ("AB", ["A>B", "A>B"], "A", 2, 0, 2),
        ("AB", ["A>B", "A>B"], "B", 0, 2, 2),
        ("AB", ["A-B", "A-B"], "A", 2, 2, 2),
        ("AB", ["A>B", "B>A"], "A", 1, 1, 2),
        # A loop counts 2 towards the degree.
        ("A", ["A-A"], "A", 2, 2, 2),
        ("A", ["A>A"], "A", 1, 1, 2),
        ("ABCD", ["A>B", "C>A", "A-D"], "A", 2, 2, 3),
    ],
)
def test_degrees(nodes, edges, node, out_degree, in_degree, degree):
    n = make_graph(nodes, *edges).nodes[node]
    assert n.out_degree == out_degree
    assert n.in_degree == in_degree
    assert n.degree == degree


def test_characteristics_follow_the_lecture_order():
    graph = make_graph("ABCD", "A>B", "C>A", "A-D")
    assert graph.characteristics("A") == [
        ("U⁺(A) = {B, D}", "výstupní okolí (následníci)"),
        ("U⁻(A) = {C, D}", "vstupní okolí (předchůdci)"),
        ("U(A) = {B, C, D}", "okolí (sousedé)"),
        ("H⁺(A) = {h1, h3}", "výstupní hrany"),
        ("H⁻(A) = {h2, h3}", "vstupní hrany"),
        ("H(A) = {h1, h2, h3}", "incidentní hrany"),
        ("δ⁺(A) = 2", "výstupní stupeň"),
        ("δ⁻(A) = 2", "vstupní stupeň"),
        ("δ(A) = 3", "stupeň"),
    ]


def formulas(graph, name):
    return [formula for formula, _ in graph.characteristics(name)]


def test_characteristics_list_nodes_in_declaration_order():
    graph = make_graph("DCBA", "A>B", "A>C", "A>D")
    assert formulas(graph, "A")[0] == "U⁺(A) = {D, C, B}"


def test_characteristics_of_isolated_node_are_empty():
    assert formulas(make_graph("A"), "A") == [
        "U(A) = ∅", "H(A) = ∅", "δ(A) = 0",
    ]


def test_undirected_graph_has_no_directed_rows():
    assert formulas(make_graph("ABC", "A-B", "C-A"), "A") == [
        "U(A) = {B, C}", "H(A) = {h1, h2}", "δ(A) = 2",
    ]


def test_mixed_graph_has_directed_rows():
    assert len(formulas(make_graph("ABC", "A-B", "A>C"), "A")) == 9


def test_edge_sets_use_labels(graph_from_text):
    graph = graph_from_text("u A; u B; h A > B :x; h B > A;")
    assert formulas(graph, "A")[3:6] == ["H⁺(A) = {x}", "H⁻(A) = {h2}", "H(A) = {x, h2}"]


def test_edge_sets_keep_parallel_edges_and_list_a_loop_once():
    graph = make_graph("AB", "A>B", "A>B", "A>A")
    assert formulas(graph, "A")[3:6] == [
        "H⁺(A) = {h1, h2, h3}", "H⁻(A) = {h3}", "H(A) = {h1, h2, h3}",
    ]


def test_node_report_aligns_names():
    graph = make_graph("AB", "A>B")
    lines = graph.node_report("A").splitlines()
    names = [cz for _, cz in graph.characteristics("A")]
    assert len(lines) == 9
    assert len({line.index(cz) for line, cz in zip(lines, names)}) == 1
