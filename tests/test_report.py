from __future__ import annotations

from conftest import make_graph


def test_properties_follow_the_assignment_order():
    graph = make_graph("ABC", "A>B", "B>C")
    assert graph.properties() == [
        ("weighted", "ohodnocený", "no"),
        ("directed", "orientovaný", "yes"),
        ("continuous", "souvislý", "yes (weak)"),
        ("plain", "prostý", "yes"),
        ("simple", "jednoduchý", "yes"),
        ("planar", "rovinný", "yes"),
        ("finite", "konečný", "yes"),
        ("complete", "úplný", "no"),
        ("regular", "regulární", "no"),
        ("bipartite", "bipartitní", "yes"),
    ]


def test_undirected_continuity_has_no_strength():
    assert ("continuous", "souvislý", "yes") in make_graph("AB", "A-B").properties()
    assert ("continuous", "souvislý", "no") in make_graph("AB").properties()


def test_report_aligns_values():
    lines = make_graph("AB", "A-B").report().splitlines()
    assert len(lines) == 10
    assert len({len(line) - len(line.split()[-1]) for line in lines}) == 1


def test_output_has_diagram_and_table(tmp_path):
    path = tmp_path / "out" / "graph.md"
    make_graph("AB", "A-B").output(path, "test")
    text = path.read_text(encoding="utf-8")
    assert text.startswith("```mermaid")
    assert "| bipartite | bipartitní | yes |" in text
    assert "### adjacency (matice sousednosti)" in text
