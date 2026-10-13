from __future__ import annotations

from dataclasses import dataclass

from .base_model import BaseModel


@dataclass
class Edge(BaseModel):

    source: str
    target: str
    directed: bool
    label: str | None
