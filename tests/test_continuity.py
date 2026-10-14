from __future__ import annotations

import pytest
from conftest import make_graph

from src.models import Continuity, OrientationStrength

STRONG = OrientationStrength.STRONG
WEAK = OrientationStrength.WEAK


@pytest.mark.parametrize(
    ("nodes", "edges", "expected"),
    [
        ("", [], Continuity.create_unoriented(True)),
        ("A", [], Continuity.create_unoriented(True)),
        ("ABC", ["A-B", "B-C"], Continuity.create_unoriented(True)),
        ("ABCD", ["A-B", "C-D"], Continuity.create_unoriented(False)),
        ("ABC", ["A-B"], Continuity.create_unoriented(False)),
    ],
)
def test_unoriented(nodes, edges, expected):
    assert make_graph(nodes, *edges).is_continuous == expected


@pytest.mark.parametrize(
    ("nodes", "edges", "expected"),
    [
        ("ABC", ["A>B", "B>C"], Continuity.create_oriented(True, WEAK)),
        ("ABC", ["A>B", "B>C", "C>A"], Continuity.create_oriented(True, STRONG)),
        ("ABC", ["A>B", "B<C"], Continuity.create_oriented(True, WEAK)),
        ("ABCD", ["A>B", "C>D"], Continuity.create_oriented(False)),
        ("ABC", ["A>B"], Continuity.create_oriented(False)),
        # Undirected edges in a directed graph can be walked both ways.
        ("ABC", ["A>B", "B-C", "C>A"], Continuity.create_oriented(True, STRONG)),
        ("ABC", ["A>B", "B-C"], Continuity.create_oriented(True, WEAK)),
    ],
)
def test_oriented(nodes, edges, expected):
    assert make_graph(nodes, *edges).is_continuous == expected


def test_strength_requires_continuity():
    with pytest.raises(ValueError):
        Continuity.create_oriented(False, STRONG)


def test_continuous_oriented_requires_strength():
    with pytest.raises(ValueError):
        Continuity.create_oriented(True)
