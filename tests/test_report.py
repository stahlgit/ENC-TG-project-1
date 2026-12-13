from __future__ import annotations

import time
from pathlib import Path

from conftest import make_graph

from src.core.grammar import parse
from src.core.graph import Graph


def test_properties_follow_the_assignment_order():
    graph = make_graph("ABC", "A>B", "B>C")
    assert graph.properties() == [
        ("weighted", "ohodnocený", "no"),
        ("directed", "orientovaný", "yes"),
        ("mixed", "smíšený", "no"),
        ("continuous", "souvislý", "yes (weak)"),
        ("plain", "prostý", "yes"),
        ("simple", "jednoduchý", "yes"),
        ("finite", "konečný", "yes"),
        ("complete", "úplný", "no"),
        ("regular", "regulární", "no"),
        ("bipartite", "bipartitní", "yes"),
        ("discrete", "diskrétní", "no"),
    ]


def test_undirected_continuity_has_no_strength():
    assert ("continuous", "souvislý", "yes") in make_graph("AB", "A-B").properties()
    assert ("continuous", "souvislý", "no") in make_graph("AB").properties()


def test_report_aligns_values():
    lines = make_graph("AB", "A-B", "A-B").report().splitlines()
    # 11 properties, 3 lists (no start node chosen, so no start and end nodes).
    assert len(lines) == 14
    # Every value starts in the same column, right after the padded label.
    assert len({len(line) - len(line.split(")", 1)[1].lstrip()) for line in lines}) == 1
    assert "parallel edges (násobné hrany)" in lines[-1] and lines[-1].endswith("{h1, h2}")


def test_output_has_diagram_and_table(tmp_path):
    path = tmp_path / "out" / "graph.md"
    make_graph("AB", "A-B").output(path, "test")
    text = path.read_text(encoding="utf-8")
    assert text.startswith("```mermaid")
    assert "| bipartite | bipartitní | yes |" in text
    assert "| loops | smyčky | ∅ |" in text
    assert "### adjacency (matice sousednosti)" in text
    assert "### adjacency, power 2 (matice sousednosti, mocnina 2)\n\n| | A | B |\n| --- | --- | --- |\n| A | 1 | 0 |" in text
    assert "### adjacency, power 3 " in text
    # No edge weights, so no length matrix.
    assert "matice délek" not in text
    assert "symetrizace" not in text


def test_output_of_directed_graph_has_symmetrization(tmp_path):
    path = tmp_path / "graph.md"
    make_graph("AB", "A>B").output(path, "test")
    assert "### symmetrization (symetrizace)\n\n```\nsym(G) = (U, H, ρ)" in path.read_text(encoding="utf-8")


def test_exam_graph_computes_every_property_quickly():
    # 171 nodes and 261 edges: a property that searches subsets of nodes would never finish here.
    start = time.perf_counter()
    graph = Graph(parse(Path(__file__).parent / "data" / "exam_graph.txt"))
    properties = {name: value for name, _, value in graph.properties()}
    assert time.perf_counter() - start < 5
    assert len(properties) == 11
