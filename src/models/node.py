from __future__ import annotations

from dataclasses import dataclass, field
from functools import cached_property

from .base_model import BaseModel
from .edge import Edge


@dataclass
class Node(BaseModel):

    name: str
    # Filled by Graph. Undirected edges are in both lists of both endpoints.
    out_edges: list[Edge] = field(default_factory=list, init=False, repr=False, compare=False)
    in_edges: list[Edge] = field(default_factory=list, init=False, repr=False, compare=False)
    
    @cached_property
    def successors(self):
        return {e.target if e.source == self.name else e.source for e in self.out_edges}

    @cached_property
    def predecessors(self):
        return {e.source if e.target == self.name else e.target for e in self.in_edges}

    @cached_property
    def neighbours(self):
        return self.successors | self.predecessors

    @cached_property
    def out_degree(self) -> int:
        return len(self.out_edges)

    @cached_property
    def in_degree(self) -> int:
        return len(self.in_edges)

    @cached_property
    def degree(self) -> int:
        # Undirected edges are in both lists, so count them only once.
        return len(self.out_edges) + sum(e.directed for e in self.in_edges)

    def __str__(self) -> str:
        return self.name