from pathlib import Path

from lark import Lark, Transformer, UnexpectedInput

from edge import Edge
from node import Node

grammar = r"""
start: stmt*
?stmt: node | edge
node: "u" NAME ";"
edge: "h" NAME OP NAME INT ":" NAME ";"
OP: ">" | "<"
NAME: /[A-Za-z_]\w*/
INT: /\d+/
%import common.WS
%ignore WS
"""

class ModelTransformer(Transformer):
    def node(self, items) -> Node:
        (name, ) = items
        return Node(str(name))
    
    def edge(self, items) -> Edge:
        #TODO: This implementation only does oriented graphs
        a, op, b, value, name, = items
        source, target = (a, b) if op == ">" else (b, a)
        return Edge(
            name=name,
            source=source, 
            target=target,
            value=value
        )

    def start(self, items):
        return items  # list[Node | Edge]
        

parser = Lark(grammar, propagate_positions=True, parser="lalr", transformer=ModelTransformer())

def parse(path: Path):
    text = path.read_text(encoding="utf-8")
    try:
        return parser.parse(text)
    except UnexpectedInput as e:
        print(f"Syntax error at line {e.line}, column {e.column}:")
        print(e.get_context(text))
        return None