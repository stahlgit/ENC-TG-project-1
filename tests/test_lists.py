from __future__ import annotations

import pytest
from conftest import make_graph


@pytest.mark.parametrize(
    ("edges", "mixed"),
    [
        ([], False),
        (["A-B"], False),
        (["A>B"], False),
        (["A>B", "B-C"], True),
    ],
)
def test_mixed(edges, mixed):
    assert make_graph("ABC", *edges).is_mixed is mixed


def test_discrete():
    assert make_graph("ABC").is_discrete is True
    assert make_graph("").is_discrete is True
    assert make_graph("ABC", "A-A").is_discrete is False


def test_isolated_nodes():
    # A loop gives its node degree 2, so it isn't isolated.
    assert make_graph("ABCD", "A>B", "C-C").isolated_nodes == ["D"]
    assert make_graph("ABC").isolated_nodes == ["A", "B", "C"]


def test_loops_by_edge_name():
    assert make_graph("AB", "A>B", "A-A", "B>B").loops == ["h2", "h3"]
    assert make_graph("AB", "A>B").loops == []


@pytest.mark.parametrize(
    ("edges", "groups"),
    [
        (["A-B", "B-C"], []),
        (["A-B", "B-A"], [["h1", "h2"]]),
        # Opposite directions aren't parallel, the same direction is.
        (["A>B", "B>A"], []),
        (["A>B", "B>A", "A>B"], [["h1", "h3"]]),
        # An undirected edge is parallel to every edge between the same nodes.
        (["A>B", "B>A", "A-B"], [["h1", "h2", "h3"]]),
        # Groups in the order of their first edge.
        (["B-C", "A>B", "C-B", "A>B"], [["h1", "h3"], ["h2", "h4"]]),
        (["A-A", "A>A"], [["h1", "h2"]]),
    ],
)
def test_parallel_edges(edges, groups):
    graph = make_graph("ABC", *edges)
    assert graph.parallel_edges == groups
    assert graph.is_plain is not groups


@pytest.mark.parametrize(
    ("nodes", "edges", "start", "end"),
    [
        # Directed: the sinks reachable from start. D isn't reachable from A.
        ("ABCDE", ["A>B", "B>C", "B>E", "D>C"], "A", ["C", "E"]),
        ("ABCDE", ["A>B", "B>C", "B>E", "D>C"], "D", ["C"]),
        # Undirected tree: the leaves, but not the start itself.
        ("ABCD", ["A-B", "B-C", "B-D"], "A", ["C", "D"]),
        ("ABCD", ["A-B", "B-C", "B-D"], "C", ["A", "D"]),
        # Mixed: B can go on to C over the undirected edge, C can only go back.
        ("ABC", ["A>B", "B-C"], "A", ["C"]),
        # The only way on from B is back to A.
        ("AB", ["A>B", "B>A"], "A", ["B"]),
        # A cycle has no dead end, an isolated start reaches nothing.
        ("ABC", ["A>B", "B>C", "C>A"], "A", []),
        ("ABC", ["B-C"], "A", []),
    ],
)
def test_end_nodes(nodes, edges, start, end):
    assert make_graph(nodes, *edges).end_nodes(start) == end


def test_lists_have_start_and_end_only_with_start():
    graph = make_graph("ABC", "A>B", "A>C")
    assert [en for en, _, _ in graph.lists()] == ["isolated nodes", "loops", "parallel edges"]
    assert graph.lists("A")[-2:] == [
        ("start node", "počáteční uzel", "A"),
        ("end nodes", "koncové uzly", "{B, C}"),
    ]


def test_lists_format():
    rows = make_graph("ABCD", "A-B", "A-B", "C-C").lists()
    assert rows == [
        ("isolated nodes", "izolované uzly", "{D}"),
        ("loops", "smyčky", "{h3}"),
        ("parallel edges", "násobné hrany", "{h1, h2}"),
    ]


def test_symmetrization_keeps_names_loops_and_parallel_edges(graph_from_text):
    graph = graph_from_text("u A 2; u B; h A > B 3 : x; h B > A 1.5; h A > A;")
    sym = graph.symmetrization()
    assert not sym.is_directed
    assert sym.edge_names == ["x", "h2", "h3"]
    assert [(e.source, e.target, e.weight) for e in sym.edges] == [("A", "B", 3), ("B", "A", graph.edges[1].weight), ("A", "A", None)]
    assert sym.nodes["A"].weight == 2
    assert sym.parallel_edges == [["x", "h2"]]
    assert sym.loops == ["h3"]
    # The original graph is unchanged.
    assert graph.is_directed and graph.nodes["A"].out_degree == 2
