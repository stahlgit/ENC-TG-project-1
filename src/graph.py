from __future__ import annotations

import json
from collections.abc import Callable, Iterable
from functools import cached_property
from pathlib import Path

from .models import Continuity, Edge, Node, OrientationStrength

from .grammar import PLACEHOLDER

# Characters that would break or alter a quoted Mermaid label, mapped to
# Mermaid entity codes. "#" must come first, the other codes contain it.
_ESCAPES = {"#": "#35;", '"': "#quot;", "<": "#lt;", ">": "#gt;", "`": "#96;"}


class Graph:
    nodes: dict[str, Node]
    slots: list[str | None]
    edges: list[Edge]
    

    is_plain: bool # prostý
    is_simple: bool # jednoduchý
    is_plannar: bool # rovinný
    is_finite: bool # konečný
    is_complete: bool # úplný
    is_regular: bool # regulární
    is_bipartite: bool # bipartitní
    

    def __init__(self, statements: Iterable[Edge | Node]) -> None:
        self.nodes = {}
        self.slots = []
        self.edges = []
        for s in statements:
            if isinstance(s, Edge):
                self.edges.append(s)
                self._link(s)
            elif s.name == PLACEHOLDER:
                self.slots.append(None)
            else:
                self.nodes[s.name] = s
                self.slots.append(s.name)

    #Graph attributes

    @cached_property
    def is_weighted(self) -> bool: # ohodnocený
        return any(x.weight is not None for x in (*self.nodes.values(), *self.edges))

    
    @cached_property 
    def is_directed(self) -> bool: # orientovaný
        return any(edge.directed for edge in self.edges)

    @cached_property
    def is_continuous(self) -> Continuity: # souvislý
        # An empty graph has no pair of nodes to disconnect, so it counts as continuous.
        if not self.nodes:
            return Continuity.create_unoriented(True)
        start = next(iter(self.nodes))

        if not self.is_directed:
            return Continuity.create_unoriented(self._reaches_all(start, lambda n: n.out_edges))

        # Weak: continuous when edge directions are ignored.
        if not self._reaches_all(start, lambda n: n.out_edges + n.in_edges):
            return Continuity.create_oriented(False)

        # Strong: start reaches every node and every node reaches start.
        strong = self._reaches_all(start, lambda n: n.out_edges) and self._reaches_all(start, lambda n: n.in_edges)
        return Continuity.create_oriented(True, OrientationStrength.STRONG if strong else OrientationStrength.WEAK)

    def _reaches_all(self, start: str, edges_of: Callable[[Node], list[Edge]]) -> bool:
        """DFS from start, following edges_of(node). True if every node is visited."""
        seen = {start}
        stack = [start]
        while stack:
            name = stack.pop()
            for edge in edges_of(self.nodes[name]):
                # The edge's other end: works for out_edges, in_edges and undirected edges alike.
                other = edge.target if edge.source == name else edge.source
                if other not in seen:
                    seen.add(other)
                    stack.append(other)
        return len(seen) == len(self.nodes)


    def output(self, path: Path, name: str):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(self.to_mermaid(str(name)), encoding="utf-8")

    def to_mermaid(self, title: str) -> str:
        # Node names are arbitrary strings, so they get safe generated ids
        # and are only ever written inside quoted labels.
        ids = {name: f"n{i}" for i, name in enumerate(self.nodes)}

        lines = ["```mermaid", "---", f"title: {json.dumps(title)}", "---", "flowchart"]
        for name, node in self.nodes.items():
            lines.append(f'{ids[name]}["{self._escape(self._caption(name, node.weight))}"]')
        for edge in self.edges:
            arrow = "-->" if edge.directed else "---"
            caption = self._caption(edge.label, edge.weight)
            if caption:
                arrow += f'|"{self._escape(caption)}"|'
            lines.append(f"{ids[edge.source]} {arrow} {ids[edge.target]}")
        lines.append("```")
        return "\n".join(lines) + "\n"

    def _link(self, edge: Edge) -> None:
        """Register the edge on its endpoints (the grammar guarantees they are declared)."""
        source, target = self.nodes[edge.source], self.nodes[edge.target]
        source.out_edges.append(edge)
        target.in_edges.append(edge)
        if not edge.directed:
            target.out_edges.append(edge)
            source.in_edges.append(edge)


    @staticmethod
    def _escape(text: str) -> str:
        for char, code in _ESCAPES.items():
            text = text.replace(char, code)
        return text

    @staticmethod
    def _caption(name: str | None, weight) -> str:
        """'name : weight' with missing parts left out, '' if both are missing."""
        return " : ".join(str(p) for p in (name, weight) if p is not None)
    
