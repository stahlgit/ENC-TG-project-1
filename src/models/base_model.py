from __future__ import annotations

from dataclasses import InitVar, dataclass, field
from decimal import Decimal


@dataclass
class BaseModel:

    raw_weight: InitVar[str | None]
    weight: int | Decimal | None = field(init=False)

    def __post_init__(self, raw_weight: str | None) -> None:
        if raw_weight is None:
            self.weight = None
        elif "." in raw_weight:
            self.weight = Decimal(raw_weight)
        else:
            self.weight = int(raw_weight)
