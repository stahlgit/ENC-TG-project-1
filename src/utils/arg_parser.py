import argparse
from pathlib import Path


def parse_arguments() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Determine the properties of a graph from an input file")
    ap.add_argument("input", type=Path, help="path to the input file")
    ap.add_argument("mermaid", type=Path, nargs="?", default=None, help="path to the mermaid output file (optional)")
    ap.add_argument("--node", action="append", default=[], dest="nodes", metavar="NAME",
                    help="print the characteristics of this node (repeatable)")
    return ap.parse_args()
