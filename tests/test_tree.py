from __future__ import annotations

import pytest

from src.core.grammar import parse


def endpoints(graph):
    return [(edge.source, edge.target) for edge in graph.edges]


def test_heap_order_builds_undirected_edges(graph_from_text):
    #       A
    #     B   C
    #    D * E F
    graph = graph_from_text("u A; u B; u C; u D; u *; u E; u F;")
    assert endpoints(graph) == [("A", "B"), ("A", "C"), ("B", "D"), ("C", "E"), ("C", "F")]
    assert not any(edge.directed for edge in graph.edges)
    assert graph.edge_names == ["h1", "h2", "h3", "h4", "h5"]
    assert graph.root == "A"
    assert graph.slots == ["A", "B", "C", "D", None, "E", "F"]


def test_tree_starts_at_root_and_ends_at_leaves(graph_from_text):
    # The root has a single child, it still isn't a leaf.
    graph = graph_from_text("u A; u B; u *; u C; u D;")
    assert endpoints(graph) == [("A", "B"), ("B", "C"), ("B", "D")]
    assert graph.end_nodes(graph.root) == ["C", "D"]


def test_tree_properties(graph_from_text):
    graph = graph_from_text("u A; u B; u C; u *; u D;")
    assert not graph.is_directed
    assert graph.is_continuous.is_continuous
    assert graph.is_simple
    assert graph.is_bipartite


def test_tree_keeps_node_weights(graph_from_text):
    graph = graph_from_text("u A 1; u * ; u B 2;")
    assert endpoints(graph) == [("A", "B")]
    assert graph.nodes["B"].weight == 2


def test_graph_without_placeholder_is_not_a_tree(graph_from_text):
    graph = graph_from_text("u A; u B; u C;")
    assert graph.edges == []
    assert graph.root is None


def parse_error(tmp_path, capsys, text: str) -> str:
    path = tmp_path / "input.txt"
    path.write_text(text, encoding="utf-8")
    assert parse(path) is None
    return capsys.readouterr().out


@pytest.mark.parametrize("text", ["u A; u B; u *; h A - B;", "u A; u B; h A - B; u *;"])
def test_tree_with_edges_is_an_error(tmp_path, capsys, text):
    out = parse_error(tmp_path, capsys, text)
    assert "can't have edges" in out
    assert f"column {text.index('h A') + 3}" in out


def test_node_under_placeholder_is_an_error(tmp_path, capsys):
    out = parse_error(tmp_path, capsys, "u A; u *; u B; u C;")
    assert "node 'C' has no parent" in out
