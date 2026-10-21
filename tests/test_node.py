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
