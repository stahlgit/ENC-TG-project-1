

from models.edge import Edge
from models.node import Node


class Graph:
    nodes: dict[str, Node]   # keeps insertion order
    edges: list[Edge]
    
    
