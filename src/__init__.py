
import sys

from .grammar import parse
from .graph import Graph
from .utils.arg_parser import parse_arguments


def main() -> None:
    args = parse_arguments()
    tree = parse(args.input)
    if tree is None:
        sys.exit(1)  # parse() already printed the error

    graph = Graph(tree)
    unknown = [name for name in args.nodes if name not in graph.nodes]
    if unknown:
        sys.exit(f"error: unknown node {', '.join(unknown)}")

    print(graph.formal_notation())
    print(graph.report(), end="")
    for name in args.nodes:
        print()
        print(graph.node_report(name), end="")
    if args.mermaid is not None:
        graph.output(args.mermaid, args.input)
    