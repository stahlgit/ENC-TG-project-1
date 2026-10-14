from __future__ import annotations

from decimal import Decimal

import pytest
from conftest import make_graph

from src.models import Edge, Node

# Weight conversion (BaseModel)

@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (None, None),
        ("3", 3),
        ("0", 0),
        ("-2", -2),
        ("+4", 4),
        ("2.5", Decimal("2.5")),
        ("-0.5", Decimal("-0.5")),
        ("3.", Decimal(3)),
        (".5", Decimal("0.5")),
        # Decimal keeps the value exact, a float would not.
        ("0.1", Decimal("0.1")),
    ],
)
def test_raw_weight_conversion(raw, expected):
    weight = Node(name="A", raw_weight=raw).weight
    # 3 == Decimal("3"), so the type has to be checked as well.
    assert type(weight) is type(expected)
    assert weight == expected


def test_edge_converts_weight_like_node():
    edge = Edge(source="A", target="B", directed=True, raw_weight="1.25", label=None)
    assert edge.weight == Decimal("1.25")


# Weights read from the input file

def test_parsed_node_weights(graph_from_text):
    graph = graph_from_text("u A 5; u B -1.5; u C;")
    assert graph.nodes["A"].weight == 5
    assert graph.nodes["B"].weight == Decimal("-1.5")
    assert graph.nodes["C"].weight is None


@pytest.mark.parametrize(
    ("edge", "weight", "label"),
    [
        ("h A > B;", None, None),
        ("h A > B 3;", 3, None),
        ("h A > B -2.5;", Decimal("-2.5"), None),
        ("h A > B :h1;", None, "h1"),
        ("h A > B 4 :h1;", 4, "h1"),
        # A number after ":" is a label, not a weight.
        ("h A > B :7;", None, "7"),
    ],
)
def test_parsed_edge_weight_and_label(graph_from_text, edge, weight, label):
    (parsed,) = graph_from_text(f"u A; u B; {edge}").edges
    assert parsed.weight == weight
    assert parsed.label == label


# Graph.is_weighted (ohodnocený)

def test_unweighted_graph(graph_from_text):
    assert not graph_from_text("u A; u B; h A > B :h1;").is_weighted


def test_graph_without_edges_is_unweighted():
    assert not make_graph("ABC").is_weighted


def test_one_weighted_edge_is_enough(graph_from_text):
    assert graph_from_text("u A; u B; u C; h A - B; h B - C 1;").is_weighted


def test_zero_is_still_a_weight(graph_from_text):
    assert graph_from_text("u A; u B; h A - B 0;").is_weighted


def test_node_weights_make_graph_weighted(graph_from_text):
    assert graph_from_text("u A 5; u B; h A - B;").is_weighted
