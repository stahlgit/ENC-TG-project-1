from __future__ import annotations

import csv
import io
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from decimal import Decimal
from typing import Union

Number = Union[int, Decimal]
# A cell holds a number, or text in the matrices that aren't numeric: signs, node names, edge sets.
Cell = Union[Number, str]

# ∞ is a Decimal, not math.inf: a float can't be added to a Decimal weight.
INF = Decimal("Infinity")


@dataclass
class Matrix:
    rows: list[str]
    cols: list[str]
    data: list[list[Cell]]

    @classmethod
    def filled(
        cls, rows: Iterable[str], cols: Iterable[str], value: Cell = 0
    ) -> Matrix:
        rows, cols = list(rows), list(cols)
        return cls(rows, cols, [[value] * len(cols) for _ in rows])

    @classmethod
    def identity(cls, labels: Iterable[str]) -> Matrix:
        matrix = cls.filled(labels, labels)
        for label in matrix.rows:
            matrix[label, label] = 1
        return matrix

    def __getitem__(self, key: tuple[str, str]) -> Cell:
        """matrix["A", "B"]: the entry in row A and column B."""
        row, col = key
        return self.data[self.rows.index(row)][self.cols.index(col)]

    def __setitem__(self, key: tuple[str, str], value: Cell) -> None:
        row, col = key
        self.data[self.rows.index(row)][self.cols.index(col)] = value

    def row(self, label) -> list[Cell]:
        return self.data[self.rows.index(label)]

    def col(self, label) -> list[Cell]:
        j = self.cols.index(label)
        return [r[j] for r in self.data]

    @property
    def is_numeric(self) -> bool:
        """True when every cell is a number, so +, @, ** and the statistics work."""
        return all(not isinstance(v, str) for row in self.data for v in row)

    def sub(self, rows: list[str], cols: list[str]) -> Matrix:
        """The part of the matrix in the given rows and columns."""
        return Matrix(rows, cols, [[self[r, c] for c in cols] for r in rows])

    def __add__(self, other: Matrix) -> Matrix:
        if (self.rows, self.cols) != (other.rows, other.cols):
            raise ValueError(
                "only matrices with the same rows and columns can be added"
            )
        data = [
            [a + b for a, b in zip(r1, r2)] for r1, r2 in zip(self.data, other.data)
        ]
        return Matrix(self.rows, self.cols, data)

    def __matmul__(self, other: Matrix) -> Matrix:
        if self.cols != other.rows:
            raise ValueError(
                "the columns of the first matrix must be the rows of the second"
            )
        inner = range(len(other.rows))
        data = [
            [
                sum(row[k] * other.data[k][j] for k in inner)
                for j in range(len(other.cols))
            ]
            for row in self.data
        ]
        return Matrix(self.rows, other.cols, data)

    def __pow__(self, k: int) -> Matrix:
        """Aᵏ by repeated multiplication. A⁰ is the identity."""
        if self.rows != self.cols:
            raise ValueError("only a square matrix has powers")
        result = Matrix.identity(self.rows)
        for _ in range(k):
            result = result @ self
        return result

    def __str__(self) -> str:
        """Aligned table with the column labels on top and the row labels on the left."""
        cells = [["", *self.cols]] + [
            [label, *map(fmt, row)] for label, row in zip(self.rows, self.data)
        ]
        widths = [max(len(row[i]) for row in cells) for i in range(len(cells[0]))]
        lines = [
            " | ".join(
                [row[0].ljust(widths[0])]
                + [c.rjust(w) for c, w in zip(row[1:], widths[1:])]
            )
            for row in cells
        ]
        lines.insert(1, "-+-".join("-" * w for w in widths))
        return "\n".join(lines) + "\n"

    def to_markdown(self) -> str:
        lines = [
            "| | " + " | ".join(self.cols) + " |",
            "| --- " * (len(self.cols) + 1) + "|",
        ]
        lines += [
            f"| {label} | " + " | ".join(map(fmt, row)) + " |"
            for label, row in zip(self.rows, self.data)
        ]
        return "\n".join(lines) + "\n"

    def to_csv(self) -> str:
        """Comma-separated, labels in the first row and column. The csv module quotes cells with commas (edge sets)."""
        out = io.StringIO()
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["", *self.cols])
        writer.writerows(
            [label, *map(fmt, row)] for label, row in zip(self.rows, self.data)
        )
        return out.getvalue()


def fmt(value: Cell | float | None) -> str:
    """'∞' for ∞, at most 4 decimal places for a float (an average), the value itself otherwise (text too)."""
    if value is None:
        return "-"
    if value == INF:
        return "∞"
    if isinstance(value, float):
        return f"{value:.4f}".rstrip("0").rstrip(".")
    return str(value)


# Row and column statistics. ∞ means "no edge" in a length matrix, so every statistic skips it.


def finite(values: Iterable[Number]) -> list[Number]:
    return [v for v in values if v != INF]


def stat_sum(values: list[Number]) -> Number:
    return sum(finite(values))


def stat_avg(values: list[Number]) -> float | None:
    values = finite(values)
    return float(sum(values)) / len(values) if values else None


def stat_min(values: list[Number]) -> Number | None:
    return min(finite(values), default=None)


def stat_max(values: list[Number]) -> Number | None:
    return max(finite(values), default=None)


def stat_nonzero(values: list[Number]) -> int:
    return sum(1 for v in finite(values) if v != 0)


# Statistics by their CLI name. A new one only needs a function and an entry here.
STATS: dict[str, Callable[[list[Number]], Number | float | None]] = {
    "sum": stat_sum,
    "avg": stat_avg,
    "min": stat_min,
    "max": stat_max,
    "nonzero": stat_nonzero,
}
