from pathlib import Path

from lark import Lark, UnexpectedInput

grammar = r"""
start: stmt*
?stmt: unit | hop
unit: "u" NAME ";"
hop: "h" NAME OP NAME INT ":" NAME ";"
OP: ">" | "<"
NAME: /[A-Za-z_]\w*/
INT: /\d+/
%import common.WS
%ignore WS
"""

parser = Lark(grammar, propagate_position=True)

def parse(path: Path):
    text = path.read_text(encoding="utf-8")
    try:
        return parser.parse(text)
    except UnexpectedInput as e:
        print(f"Syntax error at line {e.line}, column {e.column}:")
        print(e.get_context(text))
        return None