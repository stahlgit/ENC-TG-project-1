from __future__ import annotations

import pytest
from conftest import make_graph


@pytest.mark.parametrize(
    ("edges", "plain", "simple"),
    [
        ([], True, True),
        (["A-B", "B-C"], True, True),
        # Parallel undirected edges, written either way round.
        (["A-B", "A-B"], False, False),
        (["A-B", "B-A"], False, False),
        # Opposite directed edges are two different edges, same direction is a multiple edge.
        (["A>B", "B>A"], True, True),
        (["A>B", "A>B"], False, False),
        (["A>B", "B<A"], False, False),
        # An undirected edge covers both directions.
        (["A-B", "A>B"], False, False),
        (["A>B", "B-A"], False, False),
        # A single loop is allowed in a plain graph, but not in a simple one.
        (["A-A"], True, False),
        (["A>A"], True, False),
        (["A-A", "A-A"], False, False),
    ],
)
def test_plain_and_simple(edges, plain, simple):
    graph = make_graph("ABC", *edges)
    assert graph.is_plain is plain
    assert graph.is_simple is simple
