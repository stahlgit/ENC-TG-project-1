from __future__ import annotations

import pytest
from conftest import make_graph


def bipartite(left: str, right: str) -> list[str]:
    return [f"{a}-{b}" for a in left for b in right]


CUBE = ["A-B", "B-C", "C-D", "D-A", "E-F", "F-G", "G-H", "H-E", "A-E", "B-F", "C-G", "D-H"]


@pytest.mark.parametrize(
    ("nodes", "edges", "expected"),
    [
        ("", [], True),
        ("A", [], True),
        ("AB", ["A-B"], True),
        # Even cycle C4 and odd cycle C3.
        ("ABCD", ["A-B", "B-C", "C-D", "D-A"], True),
        ("ABC", ["A-B", "B-C", "C-A"], False),
        # Odd cycle C5.
        ("ABCDE", ["A-B", "B-C", "C-D", "D-E", "E-A"], False),
        ("ABCDEF", bipartite("ABC", "DEF"), True),
        ("ABCDEFGH", CUBE, True),
        # A loop can never be 2-coloured.
        ("AB", ["A-B", "A-A"], False),
        # Parallel edges in an even cycle don't matter.
        ("ABCD", ["A-B", "A-B", "B-C", "C-D", "D-A"], True),
        # Only the second component has an odd cycle.
        ("ABCDEFG", ["A-B", "B-C", "C-D", "D-A", "E-F", "F-G", "G-E"], False),
        ("ABCDE", ["A-B", "B-C", "C-D", "D-A", "E-E"], False),
    ],
)
def test_bipartite(nodes, edges, expected):
    assert make_graph(nodes, *edges).is_bipartite is expected


@pytest.mark.parametrize(
    ("edges", "expected"),
    [
        # Direction is ignored: a directed triangle is still an odd cycle.
        (["A>B", "B>C", "C>A"], False),
        (["A>B", "C>B", "C>D", "A>D"], True),
        # Mixed directed and undirected edges.
        (["A>B", "B-C", "C<A"], False),
    ],
)
def test_bipartite_directed(edges, expected):
    assert make_graph("ABCD", *edges).is_bipartite is expected
