
import sys

from .utils.arg_parser import parse_arguments

from .grammar import parse
from .graph import Graph


def main() -> None:
    args = parse_arguments()
    tree = parse(args.input)
    if tree is None:
        sys.exit(1)  # parse() already printed the error

    graph = Graph(tree)
    print(graph.formal_notation())
    print(graph.report(), end="")
    if args.mermaid is not None:
        graph.output(args.mermaid, args.input)
    