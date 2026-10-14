from __future__ import annotations

from itertools import combinations

import pytest
from conftest import make_graph


def complete(nodes: str, op: str = "-") -> list[str]:
    return [f"{a}{op}{b}" for a, b in combinations(nodes, 2)]


def bipartite(left: str, right: str) -> list[str]:
    return [f"{a}-{b}" for a in left for b in right]


PETERSEN = ["A-B", "B-C", "C-D", "D-E", "E-A", "A-F", "B-G", "C-H", "D-I", "E-J", "F-H", "H-J", "J-G", "G-I", "I-F"]
ICOSAHEDRON = [
    "A-B", "A-C", "A-D", "A-E", "A-F",
    "B-C", "C-D", "D-E", "E-F", "F-B",
    "B-G", "C-G", "C-H", "D-H", "D-I", "E-I", "E-J", "F-J", "F-K", "B-K",
    "G-H", "H-I", "I-J", "J-K", "K-G",
    "L-G", "L-H", "L-I", "L-J", "L-K",
]
CUBE = ["A-B", "B-C", "C-D", "D-A", "E-F", "F-G", "G-H", "H-E", "A-E", "B-F", "C-G", "D-H"]


@pytest.mark.parametrize(
    ("nodes", "edges", "expected"),
    [
        ("", [], True),
        ("A", [], True),
        ("ABCD", complete("ABCD"), True),
        ("ABCDE", complete("ABCDE"), False),
        ("ABCDEF", bipartite("ABC", "DEF"), False),
        # K5 minus one edge is planar.
        ("ABCDE", complete("ABCDE")[1:], True),
        ("ABCDEF", bipartite("ABC", "DEF")[1:], True),
        ("ABCDEFGH", CUBE, True),
        # Within Euler's bound, needs the K3,3 search to be caught.
        ("ABCDEFGHIJ", PETERSEN, False),
        # Planar with the maximum 3n - 6 edges: the search must finish without finding anything.
        ("ABCDEFGHIJKL", ICOSAHEDRON, True),
    ],
)
def test_planarity(nodes, edges, expected):
    assert make_graph(nodes, *edges).is_plannar is expected


def test_subdivided_k33_is_not_planar():
    # Every K3,3 edge A-D gets an inner node, X sits on A-D, Y on B-E, Z on C-F.
    edges = [e for e in bipartite("ABC", "DEF") if e not in ("A-D", "B-E", "C-F")]
    edges += ["A-X", "X-D", "B-Y", "Y-E", "C-Z", "Z-F"]
    assert make_graph("ABCDEFXYZ", *edges).is_plannar is False


def test_direction_loops_and_parallel_edges_are_ignored():
    edges = [*complete("ABCDE", ">"), "A>A", "A<B"]
    assert make_graph("ABCDE", *edges).is_plannar is False
    assert make_graph("ABCD", *complete("ABCD", ">"), "A>A", "A-B").is_plannar is True


def test_k5_in_one_component_is_enough():
    assert make_graph("ABCDEXYZ", *complete("ABCDE"), "X-Y", "Y-Z").is_plannar is False
