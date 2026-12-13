from __future__ import annotations

import sys
from decimal import Decimal

import pytest
from conftest import make_graph

from src import main
from src.models import INF, STATS, Matrix

# Matrix

def test_lookup_by_label():
    m = Matrix(["A", "B"], ["x", "y", "z"], [[1, 2, 3], [4, 5, 6]])
    assert m["B", "y"] == 5
    assert m.row("A") == [1, 2, 3]
    assert m.col("z") == [3, 6]
    assert m.sub(["B"], ["x", "z"]) == Matrix(["B"], ["x", "z"], [[4, 6]])
    m["A", "x"] += 10
    assert m["A", "x"] == 11


def test_filled_rows_are_independent():
    m = Matrix.filled("AB", "AB")
    m["A", "A"] = 1
    assert m.data == [[1, 0], [0, 0]]


def test_multiplication_keeps_the_labels():
    a = Matrix(["A", "B"], ["x", "y"], [[1, 2], [3, 4]])
    b = Matrix(["x", "y"], ["p"], [[5], [6]])
    assert a @ b == Matrix(["A", "B"], ["p"], [[17], [39]])
    with pytest.raises(ValueError):
        b @ a.sub(["A"], ["x"])


def test_power():
    a = Matrix(["A", "B"], ["A", "B"], [[1, 1], [1, 0]])
    assert (a ** 0).data == [[1, 0], [0, 1]]
    assert (a ** 1).data == a.data
    assert (a ** 5).data == [[8, 5], [5, 3]]  # Fibonacci
    with pytest.raises(ValueError):
        Matrix(["A"], ["x", "y"], [[1, 2]]) ** 2


def test_addition():
    a = Matrix(["A"], ["x"], [[1]])
    assert (a + a).data == [[2]]
    with pytest.raises(ValueError):
        a + Matrix(["B"], ["x"], [[1]])


def test_str_is_an_aligned_table():
    m = Matrix(["A", "long"], ["x", "y"], [[1, INF], [-10, Decimal("2.5")]])
    assert str(m) == (
        "     |   x |   y\n"
        "-----+-----+----\n"
        "A    |   1 |   ∞\n"
        "long | -10 | 2.5\n"
    )


def test_str_of_an_empty_matrix():
    assert str(Matrix([], [], [])) == "\n\n"


def test_to_markdown():
    m = Matrix(["A"], ["x", "y"], [[1, INF]])
    assert m.to_markdown() == "| | x | y |\n| --- | --- | --- |\n| A | 1 | ∞ |\n"


def test_to_csv_quotes_cells_with_commas():
    m = Matrix(["A", "B"], ["x", "y"], [[1, INF], ["{h1, h2}", Decimal("2.5")]])
    assert m.to_csv() == ',x,y\nA,1,∞\nB,"{h1, h2}",2.5\n'


# Statistics

@pytest.mark.parametrize(
    ("stat", "values", "expected"),
    [
        ("sum", [1, INF, 2], 3),
        ("avg", [1, INF, 2], 1.5),
        ("avg", [Decimal("0.5"), 1], 0.75),
        ("min", [3, INF, -1], -1),
        ("max", [3, INF, -1], 3),
        ("nonzero", [0, 1, INF, 2], 2),
        # Only ∞: nothing to average.
        ("sum", [INF], 0),
        ("avg", [INF], None),
        ("min", [], None),
        ("max", [INF, INF], None),
    ],
)
def test_stats_skip_infinity(stat, values, expected):
    assert STATS[stat](values) == expected


# Adjacency matrix

@pytest.mark.parametrize(
    ("nodes", "edges", "expected"),
    [
        ("AB", [], [[0, 0], [0, 0]]),
        ("AB", ["A>B"], [[0, 1], [0, 0]]),
        ("AB", ["A<B"], [[0, 0], [1, 0]]),
        ("AB", ["A-B"], [[0, 1], [1, 0]]),
        # Parallel edges are counted.
        ("AB", ["A>B", "A>B", "A-B"], [[0, 3], [1, 0]]),
        # A loop counts once, directed or not.
        ("A", ["A>A"], [[1]]),
        ("A", ["A-A"], [[1]]),
        ("ABC", ["A>B", "B-C", "C>A"], [[0, 1, 0], [0, 0, 1], [1, 1, 0]]),
    ],
)
def test_adjacency_matrix(nodes, edges, expected):
    m = make_graph(nodes, *edges).adjacency_matrix()
    assert m.rows == m.cols == list(nodes)
    assert m.data == expected


def test_adjacency_powers_count_walks():
    a = make_graph("ABC", "A>B", "B>C", "A>C").adjacency_matrix()
    assert (a ** 2)["A", "C"] == 1  # A -> B -> C
    assert (a ** 3)["A", "C"] == 0
    a = make_graph("AB", "A-B").adjacency_matrix()
    assert (a ** 2).data == [[1, 0], [0, 1]]  # there and back


# Incidence matrix

@pytest.mark.parametrize(
    ("nodes", "edges", "expected"),
    [
        ("AB", ["A>B"], [[1], [-1]]),
        ("AB", ["A<B"], [[-1], [1]]),
        ("AB", ["A-B"], [[1], [1]]),
        # A loop gets 2, directed or not.
        ("A", ["A>A"], [[2]]),
        ("A", ["A-A"], [[2]]),
        ("ABC", ["A>B", "B-C", "A>B"], [[1, 0, 1], [-1, 1, -1], [0, 1, 0]]),
        # No edges: a column-less matrix.
        ("AB", [], [[], []]),
    ],
)
def test_incidence_matrix(nodes, edges, expected):
    m = make_graph(nodes, *edges).incidence_matrix()
    assert m.rows == list(nodes)
    assert m.cols == [f"h{i}" for i in range(1, len(edges) + 1)]
    assert m.data == expected


def test_incidence_columns_use_edge_labels(graph_from_text):
    graph = graph_from_text("u A; u B; h A > B :x; h B > A;")
    assert graph.incidence_matrix().cols == ["x", "h2"]


# Length matrix

def test_length_matrix(graph_from_text):
    graph = graph_from_text("u A; u B; u C; h A > B 3; h B - C 2.5; h C > A -1;")
    assert graph.length_matrix().data == [
        [0, 3, INF],
        [INF, 0, Decimal("2.5")],
        [-1, Decimal("2.5"), 0],
    ]


def test_length_matrix_takes_the_shortest_parallel_edge(graph_from_text):
    graph = graph_from_text("u A; u B; h A > B 5; h A - B 2; h A > B 3;")
    assert graph.length_matrix().data == [[0, 2], [2, 0]]


def test_length_matrix_diagonal_is_zero_even_with_a_loop(graph_from_text):
    assert graph_from_text("u A; u B; h A > A 4; h A > B 1;").length_matrix().data == [[0, 1], [INF, 0]]


def test_length_matrix_unweighted_edge_has_length_one(graph_from_text):
    assert graph_from_text("u A; u B; u C; h A > B 2; h B > C;").length_matrix().data == [
        [0, 2, INF],
        [INF, 0, 1],
        [INF, INF, 0],
    ]


def test_length_matrix_needs_edge_weights(graph_from_text):
    # Node weights alone aren't enough.
    graph = graph_from_text("u A 1; u B; h A > B;")
    assert not graph.has_matrix("length")
    with pytest.raises(ValueError):
        graph.length_matrix()


# Signed matrix

@pytest.mark.parametrize(
    ("nodes", "edges", "expected"),
    [
        # Undirected: 1 when adjacent, parallel edges and loops too.
        ("ABC", ["A-B", "A-B", "C-C"], [[0, 1, 0], [1, 0, 0], [0, 0, 1]]),
        # Directed: + in the row of the start, - in the row of the end.
        ("ABC", ["A>B", "B>C"], [[0, "+", 0], ["-", 0, "+"], [0, "-", 0]]),
        # Edges both ways, a loop, and an undirected edge in a mixed graph.
        ("AB", ["A>B", "B>A"], [[0, "±"], ["±", 0]]),
        ("AB", ["A>B", "A>A"], [["±", "+"], ["-", 0]]),
        ("ABC", ["A>B", "B-C"], [[0, "+", 0], ["-", 0, "±"], [0, "±", 0]]),
    ],
)
def test_signed_matrix(nodes, edges, expected):
    assert make_graph(nodes, *edges).signed_matrix().data == expected


# Table of incident edges

def test_incident_edges_table(graph_from_text):
    graph = graph_from_text("u A; u B; u C; h A > B :a; h C > A :b; h B - C :c; h A > A :d;")
    m = graph.incident_edges_matrix()
    assert m.cols == ["IN", "OUT", "incidence"]
    assert m.data == [
        ["{b, d}", "{a, d}", "{a, b, d}"],
        ["{a, c}", "{c}", "{a, c}"],
        ["{c}", "{b, c}", "{b, c}"],
    ]
    assert not m.is_numeric


def test_incident_edges_table_of_undirected_graph_has_equal_columns():
    m = make_graph("ABC", "A-B", "B-C").incident_edges_matrix()
    assert all(len(set(row)) == 1 for row in m.data)
    assert m.row("C") == ["{h2}"] * 3
    assert m.row("B") == ["{h1, h2}"] * 3


def test_incident_edges_table_of_isolated_node():
    assert make_graph("AB", "A>A").incident_edges_matrix().row("B") == ["∅"] * 3


# Distance matrix

def test_distance_matrix_takes_the_shortest_path(graph_from_text):
    # A -> C directly is 9, over B only 6. Nothing leads back to A.
    graph = graph_from_text("u A; u B; u C; h A > B 2; h B > C 4; h A > C 9;")
    assert graph.distance_matrix().data == [
        [0, 2, 6],
        [INF, 0, 4],
        [INF, INF, 0],
    ]


def test_distance_matrix_without_weights_counts_edges():
    graph = make_graph("ABCD", "A-B", "B-C", "C>A")
    assert graph.distance_matrix().data == [
        [0, 1, 2, INF],
        [1, 0, 1, INF],
        [1, 1, 0, INF],
        [INF, INF, INF, 0],
    ]


def test_distance_matrix_keeps_decimals(graph_from_text):
    graph = graph_from_text("u A; u B; u C; h A - B 1.5; h B - C 2;")
    assert graph.distance_matrix()["A", "C"] == Decimal("3.5")


# Predecessor matrix

def test_predecessor_matrix():
    graph = make_graph("ABCD", "A>B", "A>C", "B>D", "C>D", "D>A")
    assert graph.predecessor_matrix().data == [
        ["-", "A", "A", "-"],
        ["-", "-", "-", "B"],
        ["-", "-", "-", "C"],
        ["D", "-", "-", "-"],
    ]


def test_predecessor_matrix_undirected_edge_goes_both_ways():
    assert make_graph("AB", "A-B").predecessor_matrix().data == [["-", "A"], ["B", "-"]]


# Reachability matrix

@pytest.mark.parametrize(
    ("nodes", "edges", "expected"),
    [
        ("A", [], [[1]]),
        ("ABC", ["A>B", "B>C"], [[1, 1, 1], [0, 1, 1], [0, 0, 1]]),
        ("ABC", ["A-B"], [[1, 1, 0], [1, 1, 0], [0, 0, 1]]),
        ("ABC", ["A>B", "B>C", "C>A"], [[1, 1, 1]] * 3),
    ],
)
def test_reachability_matrix(nodes, edges, expected):
    assert make_graph(nodes, *edges).reachability_matrix().data == expected


def test_reachability_matrix_is_the_sign_of_the_power_sum():
    graph = make_graph("ABCDEF", "A>B", "B-C", "C>D", "D>B", "E>E", "F-A")
    a = graph.adjacency_matrix()
    total = a ** 0
    for k in range(1, len(graph.nodes)):
        total = total + a ** k
    assert graph.reachability_matrix().data == [[int(v > 0) for v in row] for row in total.data]


def test_empty_graph_matrices():
    graph = make_graph("")
    for name in ("adjacency", "signed", "incidence", "distance", "predecessor", "reachability"):
        assert graph.matrix(name) == Matrix([], [], [])
    assert graph.incident_edges_matrix() == Matrix([], ["IN", "OUT", "incidence"], [])
    assert not graph.has_matrix("length")


# CLI

@pytest.fixture
def run(tmp_path, monkeypatch, capsys):
    """run("--matrix", "adjacency"): the matrix part of the output for a small weighted graph."""
    path = tmp_path / "input.txt"
    path.write_text("u A; u B; u C; h A > B 2; h B > C 4; h A > C 9;", encoding="utf-8")
    monkeypatch.chdir(tmp_path)  # the markdown goes to out.md in the working directory

    def call(*args: str) -> str:
        monkeypatch.setattr(sys, "argv", ["prog", "-i", str(path), *args])
        main()
        out = capsys.readouterr().out
        return out[out.index(" matrix ("):].split("\n", 1)[1]
    return call


def test_cli_prints_the_matrix(run):
    assert run("--matrix", "adjacency") == (
        "  | A | B | C\n"
        "--+---+---+--\n"
        "A | 0 | 1 | 1\n"
        "B | 0 | 0 | 1\n"
        "C | 0 | 0 | 0\n"
    )


def test_cli_power(run):
    assert run("--matrix", "adjacency", "--power", "2", "--row", "A") == (
        "  | A | B | C\n"
        "--+---+---+--\n"
        "A | 0 | 0 | 1\n"
    )


def test_cli_stat_of_row_and_column(run):
    out = run("--matrix", "length", "--row", "A", "--col", "C", "--stat", "avg")
    # The diagonal 0 counts, ∞ doesn't.
    assert out.endswith("A | 9\navg(row A) = 3.6667\navg(col C) = 4.3333\n")


@pytest.mark.parametrize(
    "args",
    [
        ["--row", "A"],
        ["--matrix", "adjacency", "--stat", "sum"],
        ["--matrix", "adjacency", "--power", "-1"],
    ],
)
def test_cli_rejects_incomplete_options(run, args):
    with pytest.raises(SystemExit):
        run(*args)


@pytest.mark.parametrize(
    "args",
    [
        ["--matrix", "incidence", "--power", "2"],
        ["--matrix", "adjacency", "--row", "X"],
        ["--matrix", "incidence", "--col", "A"],
        # Text cells: no powers, no statistics.
        ["--matrix", "signed", "--power", "2"],
        ["--matrix", "predecessor", "--row", "A", "--stat", "sum"],
    ],
)
def test_cli_rejects_bad_matrix_requests(run, args):
    with pytest.raises(SystemExit, match="error:"):
        run(*args)


def test_cli_rejects_length_matrix_without_weights(tmp_path, monkeypatch):
    path = tmp_path / "input.txt"
    path.write_text("u A; u B; h A > B;", encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["prog", "-i", str(path), "--matrix", "length"])
    with pytest.raises(SystemExit, match="needs a graph with edge weights"):
        main()


def test_cli_prints_a_text_matrix(run):
    assert run("--matrix", "predecessor", "--row", "A") == (
        "  | A | B | C\n"
        "--+---+---+--\n"
        "A | - | A | A\n"
    )


def test_cli_writes_out_md_with_every_matrix_and_the_asked_power(run, tmp_path):
    run("--matrix", "adjacency", "--power", "4")
    text = (tmp_path / "out.md").read_text(encoding="utf-8")
    for heading in ("adjacency (", "signed (", "incidence (", "incident_edges (", "length (",
                    "distance (", "predecessor (", "reachability ("):
        assert f"### {heading}" in text
    assert [k for k in range(1, 6) if f"### adjacency, power {k} " in text] == [2, 3, 4]


def test_cli_writes_every_matrix_to_csv(run, tmp_path):
    run("--matrix", "adjacency", "--power", "4", "--csv", "csv")
    names = sorted(path.stem for path in (tmp_path / "csv").iterdir())
    assert names == sorted(["adjacency", "adjacency_power_2", "adjacency_power_3", "adjacency_power_4", "signed",
                            "incidence", "incident_edges", "length", "distance", "predecessor", "reachability"])
    assert (tmp_path / "csv" / "length.csv").read_text(encoding="utf-8") == ",A,B,C\nA,0,2,9\nB,∞,0,4\nC,∞,∞,0\n"


def test_cli_writes_no_csv_without_the_option(run, tmp_path):
    run("--matrix", "adjacency")
    assert not (tmp_path / "csv").exists()
