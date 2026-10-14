from __future__ import annotations

from dataclasses import dataclass

from .base_model import BaseModel


@dataclass
class Node(BaseModel):

    name: str

    def __str__(self) -> str:
        return self.name