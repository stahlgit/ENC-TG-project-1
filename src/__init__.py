
import sys

from .core.grammar import parse
from .core.graph import MATRICES, Graph
from .models import STATS
from .models.matrix import fmt
from .utils.arg_parser import parse_arguments


def main() -> None:
    args = parse_arguments()
    tree = parse(args.input)
    if tree is None:
        sys.exit(1)  # parse() already printed the error

    graph = Graph(tree)
    unknown = [name for name in [*args.nodes, args.start] if name is not None and name not in graph.nodes]
    if unknown:
        sys.exit(f"error: unknown node {', '.join(unknown)}")

    # A binary tree starts at its root unless --start says otherwise.
    start = args.start if args.start is not None else graph.root

    print(graph.formal_notation())
    print(graph.report(start), end="")
    if graph.is_directed:
        print()
        print("symmetrization (symetrizace)")
        print(graph.symmetrization().formal_notation("sym(G)"), end="")
    for name in args.nodes:
        print()
        print(graph.node_report(name), end="")
    if args.matrix is not None:
        print()
        print_matrix(graph, args)
    if args.mermaid is not None:
        graph.output(args.mermaid, args.input, start)


def print_matrix(graph: Graph, args) -> None:
    """The --matrix part of the output: the (powered) matrix, or its selected rows and columns."""
    matrix = graph.matrix(args.matrix)
    title = f"{args.matrix} matrix ({dict(MATRICES)[args.matrix]})"
    if args.power is not None:
        if matrix.rows != matrix.cols:
            sys.exit(f"error: the {args.matrix} matrix is not square, it has no powers")
        matrix = matrix ** args.power
        title += f", power {args.power}"
    for flag, wanted, labels in (("row", args.rows, matrix.rows), ("col", args.cols, matrix.cols)):
        unknown = [label for label in wanted if label not in labels]
        if unknown:
            sys.exit(f"error: unknown {flag} {', '.join(unknown)}")

    print(title)
    print(matrix.sub(args.rows or matrix.rows, args.cols or matrix.cols), end="")
    if args.stat:
        stat = STATS[args.stat]
        for label in args.rows:
            print(f"{args.stat}(row {label}) = {fmt(stat(matrix.row(label)))}")
        for label in args.cols:
            print(f"{args.stat}(col {label}) = {fmt(stat(matrix.col(label)))}")
