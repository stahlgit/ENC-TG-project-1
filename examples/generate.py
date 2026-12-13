"""Generate example inputs, mostly big graphs (100+ nodes) like the ones on the test.

Run from the project root: python examples/generate.py
The seed is fixed, so the files only change when this script does.
"""
from __future__ import annotations

import random
from pathlib import Path

OUT = Path(__file__).parent
rng = random.Random(42)


def write(name: str, nodes: list[str], edges: list[tuple[str, str, str, object]],
          weights: dict[str, int] | None = None, labels: bool = True) -> None:
    """edges are (a, op, b, weight or None), op is ">", "<" or "-"."""
    weights = weights or {}
    lines = [f"u {n} {weights[n]};" if n in weights else f"u {n};" for n in nodes]
    for i, (a, op, b, w) in enumerate(edges, start=1):
        line = f"h {a} {op} {b}"
        if w is not None:
            line += f" {w}"
        if labels:
            line += f" :h{i}"
        lines.append(line + ";")
    (OUT / name).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{name}: {len(nodes)} nodes, {len(edges)} edges")


def names(n: int, prefix: str = "N") -> list[str]:
    return [f"{prefix}{i}" for i in range(1, n + 1)]


def connected(nodes: list[str], extra: int, op, weight) -> list[tuple]:
    """A random spanning tree (so the graph is connected) plus extra random edges, no loops or parallels."""
    edges, seen = [], set()

    def add(a, b):
        if a == b or (a, b) in seen or (b, a) in seen:
            return False
        seen.add((a, b))
        edges.append((a, op(), b, weight()))
        return True

    order = nodes[:]
    rng.shuffle(order)
    for i in range(1, len(order)):
        add(order[rng.randrange(i)], order[i])
    while extra:
        extra -= add(rng.choice(nodes), rng.choice(nodes))
    return edges


def main() -> None:
    w = lambda: rng.randint(1, 20)
    none = lambda: None

    # Directed, weighted, connected: the typical test graph.
    nodes = names(100)
    write("big-directed-weighted.txt", nodes, connected(nodes, 150, lambda: rng.choice("><"), w))

    # Undirected, weighted.
    nodes = names(120)
    write("big-undirected-weighted.txt", nodes, connected(nodes, 120, lambda: "-", w))

    # Mixed (directed and undirected edges), unweighted, node weights.
    nodes = names(100)
    write("big-mixed.txt", nodes, connected(nodes, 100, lambda: rng.choice("><-"), none),
          weights={n: rng.randint(1, 9) for n in nodes})

    # Multigraph: parallel edges and loops on top of a connected directed graph.
    nodes = names(100)
    edges = connected(nodes, 80, lambda: ">", w)
    for a, op, b, _ in rng.sample(edges, 20):
        edges.append((a, op, b, w()))
    for n in rng.sample(nodes, 10):
        edges.append((n, ">", n, w()))
    rng.shuffle(edges)
    write("big-multigraph.txt", nodes, edges)

    # Disconnected: three components and some isolated nodes.
    nodes, edges = names(110), []
    for part in (nodes[:40], nodes[40:75], nodes[75:105]):
        edges += connected(part, 20, lambda: rng.choice("><"), w)
    write("big-disconnected.txt", nodes, edges)

    # Bipartite: edges only between the L and R sides.
    left, right = names(50, "L"), names(50, "R")
    edges, seen = [], set()
    while len(edges) < 180:
        a, b = rng.choice(left), rng.choice(right)
        if (a, b) not in seen:
            seen.add((a, b))
            edges.append((a, "-", b, w()))
    write("big-bipartite.txt", left + right, edges)

    # Planar: a 10x10 grid with a few diagonals.
    side = 10
    cell = lambda r, c: f"R{r}C{c}"
    nodes = [cell(r, c) for r in range(side) for c in range(side)]
    edges = []
    for r in range(side):
        for c in range(side):
            if c + 1 < side:
                edges.append((cell(r, c), "-", cell(r, c + 1), w()))
            if r + 1 < side:
                edges.append((cell(r, c), "-", cell(r + 1, c), w()))
            if r + 1 < side and c + 1 < side and rng.random() < 0.2:
                edges.append((cell(r, c), "-", cell(r + 1, c + 1), w()))
    write("big-grid-planar.txt", nodes, edges)

    # Regular: a 4-regular circulant graph, every node joined to its 2 neighbours on each side.
    nodes = names(100)
    edges = [(nodes[i], "-", nodes[(i + k) % 100], None) for i in range(100) for k in (1, 2)]
    write("big-regular.txt", nodes, edges, labels=False)

    # Complete undirected graph K30 (435 edges).
    nodes = names(30, "K")
    write("complete-30.txt", nodes, [(a, "-", b, None) for i, a in enumerate(nodes) for b in nodes[i + 1:]],
          labels=False)

    # Discrete: nodes only, no edges.
    write("discrete-100.txt", names(100), [])

    # Binary tree: 127 heap slots (7 levels), random subtrees cut off and replaced by placeholders.
    slots = [True] * 127
    for i in range(1, 127):
        if not slots[(i - 1) // 2] or (i >= 3 and rng.random() < 0.12):
            slots[i] = False
    nodes = [f"T{i}" if present else "*" for i, present in enumerate(slots)]
    write("big-binary-tree.txt", nodes, [], labels=False)

    # Stress test: 300 nodes, directed, weighted.
    nodes = names(300)
    write("huge-directed-300.txt", nodes, connected(nodes, 500, lambda: ">", w))


if __name__ == "__main__":
    main()
