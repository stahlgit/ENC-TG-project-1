from __future__ import annotations

import json
from collections.abc import Iterable
from pathlib import Path

from models.edge import Edge
from models.node import Node

from .grammar import PLACEHOLDER

# Characters that would break or alter a quoted Mermaid label, mapped to
# Mermaid entity codes. "#" must come first, the other codes contain it.
_ESCAPES = {"#": "#35;", '"': "#quot;", "<": "#lt;", ">": "#gt;", "`": "#96;"}


class Graph:
    nodes: dict[str, Node]
    slots: list[str | None]
    edges: list[Edge]

    def __init__(self, statements: Iterable[Edge | Node]) -> None:
        self.nodes = {}
        self.slots = []
        self.edges = []
        for s in statements:
            if isinstance(s, Edge):
                self.edges.append(s)
            elif s.name == PLACEHOLDER:
                self.slots.append(None)
            else:
                self.nodes[s.name] = s
                self.slots.append(s.name)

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

    @staticmethod
    def _escape(text: str) -> str:
        for char, code in _ESCAPES.items():
            text = text.replace(char, code)
        return text

    @staticmethod
    def _caption(name: str | None, weight) -> str:
        """'name : weight' with missing parts left out, '' if both are missing."""
        return " : ".join(str(p) for p in (name, weight) if p is not None)