import argparse
from pathlib import Path

from .grammar import parse


def main() -> None:
    ap = argparse.ArgumentParser(description="Check syntax of an input file")
    ap.add_argument("input", type=Path, help="path to the input file")
    args = ap.parse_args()

    tree = parse(args.input)
    if tree is not None:
        print("Syntax OK")