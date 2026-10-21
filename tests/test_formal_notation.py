from __future__ import annotations

from conftest import make_graph


def test_directed_edges_are_ordered_pairs():
    assert make_graph("ABC", "A>B", "C<B").formal_notation() == (
        "G = (U, H, ρ)\n"
        "U = {A, B, C}\n"
        "H = {h1, h2}\n"
        "ρ(h1) = (A, B)\n"
        "ρ(h2) = (B, C)\n"
    )


def test_undirected_edges_are_unordered_pairs():
    assert make_graph("AB", "A-B").formal_notation().splitlines()[-1] == "ρ(h1) = [A, B]"


def test_mixed_graph_uses_both_pairs():
    lines = make_graph("ABC", "A>B", "B-C").formal_notation().splitlines()
    assert lines[-2:] == ["ρ(h1) = (A, B)", "ρ(h2) = [B, C]"]


def test_loop():
    assert make_graph("A", "A>A").formal_notation().splitlines()[-1] == "ρ(h1) = (A, A)"


def test_empty_sets():
    assert make_graph("").formal_notation() == "G = (U, H, ρ)\nU = ∅\nH = ∅\n"
    assert make_graph("A").formal_notation().splitlines()[1:] == ["U = {A}", "H = ∅"]


def test_labels_are_used_as_names_in_file_order(graph_from_text):
    graph = graph_from_text("u A; u B; h A > B :h2; h A < B :h1;")
    assert graph.edge_names == ["h2", "h1"]
    assert graph.formal_notation().splitlines()[2:] == ["H = {h2, h1}", "ρ(h2) = (A, B)", "ρ(h1) = (B, A)"]


def test_generated_names_skip_labels(graph_from_text):
    # The unlabelled first edge would be h1, but a label already uses that name.
    graph = graph_from_text("u A; u B; h A > B; h A - B :h1; h B > A;")
    assert graph.edge_names == ["h2", "h1", "h3"]


def test_weights(graph_from_text):
    graph = graph_from_text("u A 3; u B; h A > B 1.5 :x; h B - A;")
    assert graph.formal_notation() == (
        "G = (U, H, ρ, w)\n"
        "U = {A, B}\n"
        "H = {x, h2}\n"
        "ρ(x) = (A, B)\n"
        "ρ(h2) = [B, A]\n"
        "w(A) = 3\n"
        "w(x) = 1.5\n"
    )
