from pathlib import Path

from lark import Lark, Token, Transformer, UnexpectedInput
from lark.exceptions import VisitError
from lark.tree import ParseTree

from ..models import Edge, Node

# Identifiers are "any string", so NAME, NUMBER and LABEL overlap. That works
# because the LALR contextual lexer only tries the terminals the parser expects
# at that position (e.g. after "u" only NAME, after the second node only
# NUMBER, ":" or ";"). Tokens therefore have to be separated by whitespace.
grammar = r"""
start: stmt*
?stmt: node | edge
node: "u" NAME [NUMBER] ";"
edge: "h" NAME OP NAME [NUMBER] [":" LABEL] ";"
OP: "<" | "-" | ">"
NAME: /[^\s;]+/
NUMBER: /[+-]?(\d+(\.\d*)?|\.\d+)/
LABEL: /[^\s;]([^;\n]*[^\s;])?/
%import common.WS
%ignore WS
"""

# Placeholder for an omitted node in a binary tree, may be declared repeatedly.
PLACEHOLDER = "*"


class SemanticError(Exception):
    def __init__(self, message: str, token: Token):
        super().__init__(message)
        self.line: int = token.line or 1
        self.column: int = token.column or 1


class ModelTransformer(Transformer):
    """Builds Node/Edge objects. Statements are visited in file order,
    so `declared` holds exactly the nodes defined before the current line."""

    def __init__(self):
        super().__init__()
        self.declared = set()
        # Name of every node statement, placeholders too, for the binary-tree checks in start().
        self.slots: list[Token] = []
        self.first_edge: Token | None = None

    def node(self, items) -> Node:
        name, weight = items
        self.slots.append(name)
        if str(name) != PLACEHOLDER:
            if name in self.declared:
                raise SemanticError(f"node '{name}' is already declared", name)
            self.declared.add(str(name))
        return Node(name=str(name), raw_weight=weight)

    def edge(self, items) -> Edge:
        a, op, b, weight, label = items
        if self.first_edge is None:
            self.first_edge = a
        for endpoint in (a, b):
            if str(endpoint) == PLACEHOLDER:
                raise SemanticError(f"placeholder '{PLACEHOLDER}' cannot be used in an edge", endpoint)
            if endpoint not in self.declared:
                raise SemanticError(f"node '{endpoint}' is used before it is declared", endpoint)
        source, target = (b, a) if op == "<" else (a, b)
        return Edge(
            source=str(source),
            target=str(target),
            directed=op != "-",
            raw_weight=weight,
            label=str(label) if label is not None else None,
        )

    def start(self, items):
        # A placeholder makes the input a binary tree, Graph builds its edges from the node order.
        if PLACEHOLDER in self.slots:
            if self.first_edge is not None:
                raise SemanticError(f"a binary tree (a file with '{PLACEHOLDER}') can't have edges, "
                                    "they come from the node order", self.first_edge)
            for i, name in enumerate(self.slots[1:], start=1):
                if name != PLACEHOLDER and self.slots[(i - 1) // 2] == PLACEHOLDER:
                    raise SemanticError(f"node '{name}' has no parent, its parent's place is '{PLACEHOLDER}'", name)
        return items  # list[Node | Edge]

def parse(path: Path):
    text = path.read_text(encoding="utf-8")
    try:
        tree: ParseTree = Lark(grammar, parser="lalr").parse(text)
        return ModelTransformer().transform(tree)
    except UnexpectedInput as e:
        print(f"Syntax error at line {e.line}, column {e.column}:")
        print(e.get_context(text))
    except VisitError as e:
        if not isinstance(e.orig_exc, SemanticError):
            raise
        err = e.orig_exc
        print(f"Error at line {err.line}, column {err.column}: {err}")
        print(text.splitlines()[err.line - 1])
        print(" " * (err.column - 1) + "^")
    return None
