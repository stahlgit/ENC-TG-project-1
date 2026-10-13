from dataclasses import dataclass


@dataclass
class Edge:
    
    name : str
    value : int
    source: str
    target: str
    