from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class OrientationStrength(Enum):
    STRONG = "strong"
    WEAK = "weak"

@dataclass
class Continuity:
    is_continuous: bool
    is_oriented: bool
    orientation_strength: OrientationStrength | None 
    
    def __post_init__(self):
        """Enforcing domain boundaries immediately after initialization."""
        # Rule 1: Unoriented graphs cannot have an orientation strength
        if not self.is_oriented and self.orientation_strength is not None:
            raise ValueError(
                "Domain Error: An unoriented graph cannot have a strong/weak orientation assigned."
            )
        
        # Rule 2: Continuous oriented graphs *must* specify strong or weak
        if self.is_oriented and self.is_continuous and self.orientation_strength is None:
            raise ValueError(
                "Domain Error: A continuous oriented graph must specify its orientation_strength (STRONG or WEAK)."
            )

        # Rule 3: Discontinuous graphs cannot have an orientation strength
        if not self.is_continuous and self.orientation_strength is not None:
            raise ValueError(
                "Domain Error: A discontinuous graph cannot have a strong/weak orientation assigned."
            )
            
    @classmethod
    def create_unoriented(cls, is_continuous: bool) -> Continuity:
        return cls(is_continuous=is_continuous, is_oriented=False, orientation_strength=None)

    @classmethod
    def create_oriented(cls, is_continuous: bool, strength: OrientationStrength | None = None) -> Continuity:
        return cls(is_continuous=is_continuous, is_oriented=True, orientation_strength=strength)