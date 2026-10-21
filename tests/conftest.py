from __future__ import annotations

from collections.abc import Callable

import pytest

from src.core.grammar import parse
from src.core.graph import Graph
from src.models import Edge, Node


def make_graph(nodes: str, *edges: str) -> Graph:
    """Build a graph from short specs: make_graph("ABC", "A>B", "B-C", "C<A").

    Every node name is one character; ">" and "<" are directed edges, "-" is undirected.
    """
    statements: list[Edge | Node] = [Node(name=n, raw_weight=None) for n in nodes]
    for a, op, b in edges:
        source, target = (b, a) if op == "<" else (a, b)
        statements.append(Edge(source=source, target=target, directed=op != "-", raw_weight=None, label=None))
    return Graph(statements)


@pytest.fixture
def graph_from_text(tmp_path) -> Callable[[str], Graph]:
    """Parse input-file text through the real grammar: graph_from_text("u A; u B; h A > B 3;")."""
    def build(text: str) -> Graph:
        path = tmp_path / "input.txt"
        path.write_text(text, encoding="utf-8")
        statements = parse(path)
        assert statements is not None, "input failed to parse"
        return Graph(statements)
    return build
