from __future__ import annotations

import pytest
from conftest import make_graph


@pytest.mark.parametrize(
    ("nodes", "edges", "expected"),
    [
        ("", [], True),
        ("A", [], True),
        # Discrete graph: every degree is 0.
        ("ABC", [], True),
        ("ABC", ["A-B", "B-C", "C-A"], True),
        # Path: the ends have degree 1, the middle has degree 2.
        ("ABC", ["A-B", "B-C"], False),
        ("ABCD", ["A-B", "C-D"], True),
        ("ABCD", ["A-B", "A-C", "A-D", "B-C", "B-D", "C-D"], True),
        # Star K1,3.
        ("ABCD", ["A-B", "A-C", "A-D"], False),
        # An undirected loop counts 2 towards the degree.
        ("AB", ["A-A", "B-B"], True),
        ("AB", ["A-A", "A-B"], False),
        ("ABC", ["A-A", "B-C", "B-C"], True),
    ],
)
def test_regular(nodes, edges, expected):
    assert make_graph(nodes, *edges).is_regular is expected


@pytest.mark.parametrize(
    ("edges", "expected"),
    [
        # Directed cycle: every node has out-degree 1 and in-degree 1.
        (["A>B", "B>C", "C>A"], True),
        # Directed path: A has no predecessor, C has no successor.
        (["A>B", "B>C"], False),
        # Every node has in-degree = out-degree, but not the same as the other nodes.
        (["A>B", "B>A", "B>C", "C>B"], False),
        (["A>B", "B>A", "B>C", "C>B", "C>A", "A>C"], True),
    ],
)
def test_regular_directed(edges, expected):
    assert make_graph("ABC", *edges).is_regular is expected
