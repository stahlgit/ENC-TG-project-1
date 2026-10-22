import argparse
from pathlib import Path

from ..core.graph import MATRICES
from ..models import STATS


def parse_arguments() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Determine the properties of a graph from an input file")
    ap.add_argument("input", type=Path, help="path to the input file")
    ap.add_argument("mermaid", type=Path, nargs="?", default=Path("out.md"),
                    help="path to the markdown output file: diagram, properties, all matrices (default: out.md)")
    ap.add_argument("--node", action="append", default=[], dest="nodes", metavar="NAME",
                    help="print the characteristics of this node (repeatable)")
    ap.add_argument("--start", metavar="NAME",
                    help="start node (počáteční uzel): also prints the end nodes (koncové uzly) reachable from it")
    ap.add_argument("--matrix", choices=[en for en, _ in MATRICES], help="print this matrix")
    ap.add_argument("--power", type=int, metavar="K",
                    help="raise the matrix to the K-th power first (for adjacency, the markdown gets it too)")
    ap.add_argument("--row", action="append", default=[], dest="rows", metavar="LABEL",
                    help="print only this row of the matrix (repeatable)")
    ap.add_argument("--col", action="append", default=[], dest="cols", metavar="LABEL",
                    help="print only this column of the matrix (repeatable)")
    ap.add_argument("--stat", choices=list(STATS), help="apply this statistic to every selected row and column")
    args = ap.parse_args()
    if args.matrix is None and (args.power is not None or args.rows or args.cols or args.stat):
        ap.error("--power, --row, --col and --stat need --matrix")
    if args.stat and not (args.rows or args.cols):
        ap.error("--stat needs --row or --col")
    if args.power is not None and args.power < 0:
        ap.error("--power must not be negative")
    return args
