from __future__ import annotations

from dataclasses import dataclass, field

from .base_model import BaseModel
from .edge import Edge


@dataclass
class Node(BaseModel):

    name: str
    # Filled by Graph. Undirected edges are in both lists of both endpoints.
    out_edges: list[Edge] = field(default_factory=list, init=False, repr=False, compare=False)
    in_edges: list[Edge] = field(default_factory=list, init=False, repr=False, compare=False)

    def __str__(self) -> str:
        return self.name