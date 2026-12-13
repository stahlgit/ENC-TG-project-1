"""
usage: python -m src -i FILE [-o FILE] [--csv DIR] [--node NAME]... [--start NAME]
                     [--matrix NAME [--power K] [--row LABEL]... [--col LABEL]... [--stat NAME]]

    -i, --input FILE    graph to analyze (required)
    -o, --output FILE   markdown report: diagram, properties, all matrices (default: out.md)
    --csv DIR           also write every matrix of the report to DIR/<matrix>.csv
    --node NAME         print the characteristics of node NAME (repeatable)
    --start NAME        start node, also prints the end nodes reachable from it
    --matrix NAME       print one matrix:
                            adjacency, signed, incidence, incident_edges, reachability,
                            length*, distance*, predecessor*    (* weighted graph only)
    --power K           raise the matrix to the K-th power first, K >= 0
                            (square numeric matrix only, adjacency^K also goes to the report)
    --row LABEL         print only this row (repeatable)
    --col LABEL         print only this column (repeatable)
    --stat NAME         sum | avg | min | max | nonzero of every selected row and column

rules:
    --power, --row, --col, --stat   need --matrix
    --stat                          needs --row or --col

examples:
    python -m src -i graph.txt
    python -m src -i graph.txt -o report.md --csv out/
    python -m src -i graph.txt --node A --node C --start A
    python -m src -i graph.txt --matrix distance --row A --stat max
    python -m src -i graph.txt --matrix adjacency --power 2 --row A --col F --stat nonzero
"""

import argparse
from pathlib import Path

from ..core.graph import MATRICES
from ..models import STATS


def parse_arguments() -> argparse.Namespace:
    ap = argparse.ArgumentParser(
        description="Determine the properties of a graph from an input file"
    )

    ap.add_argument(
        "-i",
        "--input",
        type=Path,
        required=True,
        metavar="FILE",
        help="path to the input file",
    )
    ap.add_argument(
        "-o",
        "--output",
        type=Path,
        default=Path("out.md"),
        metavar="FILE",
        help="path to the markdown output file: diagram, properties, all matrices (default: out.md)",
    )
    ap.add_argument(
        "--csv",
        type=Path,
        metavar="DIR",
        help="also write every matrix of the markdown to DIR/<matrix>.csv",
    )
    ap.add_argument(
        "--node",
        action="append",
        default=[],
        dest="nodes",
        metavar="NAME",
        help="print the characteristics of this node (repeatable)",
    )
    ap.add_argument(
        "--start",
        metavar="NAME",
        help="start node (počáteční uzel): also prints the end nodes (koncové uzly) reachable from it",
    )
    ap.add_argument(
        "--matrix", choices=[en for en, _ in MATRICES], help="print this matrix"
    )
    ap.add_argument(
        "--power",
        type=int,
        metavar="K",
        help="raise the matrix to the K-th power first (for adjacency, the markdown gets it too)",
    )
    ap.add_argument(
        "--row",
        action="append",
        default=[],
        dest="rows",
        metavar="LABEL",
        help="print only this row of the matrix (repeatable)",
    )
    ap.add_argument(
        "--col",
        action="append",
        default=[],
        dest="cols",
        metavar="LABEL",
        help="print only this column of the matrix (repeatable)",
    )
    ap.add_argument(
        "--stat",
        choices=list(STATS),
        help="apply this statistic to every selected row and column",
    )
    args = ap.parse_args()
    if args.matrix is None and (
        args.power is not None or args.rows or args.cols or args.stat
    ):
        ap.error("--power, --row, --col and --stat need --matrix")
    if args.stat and not (args.rows or args.cols):
        ap.error("--stat needs --row or --col")
    if args.power is not None and args.power < 0:
        ap.error("--power must not be negative")
    return args
