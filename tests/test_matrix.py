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
        ("A", ["A>A"], [[0]]),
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
        [INF, 3, INF],
        [INF, INF, Decimal("2.5")],
        [-1, Decimal("2.5"), INF],
    ]


def test_length_matrix_takes_the_shortest_parallel_edge(graph_from_text):
    graph = graph_from_text("u A; u B; h A > B 5; h A - B 2; h A > B 3;")
    assert graph.length_matrix().data == [[INF, 2], [2, INF]]


def test_length_matrix_loop_is_on_the_diagonal(graph_from_text):
    assert graph_from_text("u A; h A > A 4;").length_matrix().data == [[4]]


def test_unweighted_edge_has_length_one():
    assert make_graph("AB", "A>B").length_matrix().data == [[INF, 1], [INF, INF]]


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


def test_empty_graph_matrices():
    graph = make_graph("")
    for name in ("adjacency", "incidence", "length", "reachability"):
        assert graph.matrix(name) == Matrix([], [], [])


# CLI

@pytest.fixture
def run(tmp_path, monkeypatch, capsys):
    """run("--matrix", "adjacency"): the matrix part of the output for a small weighted graph."""
    path = tmp_path / "input.txt"
    path.write_text("u A; u B; u C; h A > B 2; h B > C 4; h A > C 9;", encoding="utf-8")

    def call(*args: str) -> str:
        monkeypatch.setattr(sys, "argv", ["prog", str(path), *args])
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
    assert out.endswith("A | 9\navg(row A) = 5.5\navg(col C) = 6.5\n")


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
    ],
)
def test_cli_rejects_bad_matrix_requests(run, args):
    with pytest.raises(SystemExit, match="error:"):
        run(*args)
