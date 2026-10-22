from __future__ import annotations

import json
from collections import Counter
from collections.abc import Callable, Iterable, Iterator
from functools import cached_property
from itertools import combinations
from pathlib import Path

from .grammar import PLACEHOLDER
from ..models import INF, Continuity, Edge, Matrix, Node, OrientationStrength

# Characters that would break or alter a quoted Mermaid label, mapped to
# Mermaid entity codes. "#" must come first, the other codes contain it.
_ESCAPES = {"#": "#35;", '"': "#quot;", "<": "#lt;", ">": "#gt;", "`": "#96;"}

# Graph properties in the order of the assignment: (attribute, English name, Czech name).
_PROPERTIES = [
    ("is_weighted", "weighted", "ohodnocený"),
    ("is_directed", "directed", "orientovaný"),
    ("is_mixed", "mixed", "smíšený"),
    ("is_continuous", "continuous", "souvislý"),
    ("is_plain", "plain", "prostý"),
    ("is_simple", "simple", "jednoduchý"),
    ("is_planar", "planar", "rovinný"),
    ("is_finite", "finite", "konečný"),
    ("is_complete", "complete", "úplný"),
    ("is_regular", "regular", "regulární"),
    ("is_bipartite", "bipartite", "bipartitní"),
    ("is_discrete", "discrete", "diskrétní"),
]

# Node characteristics in the order of the lecture: (Node attribute, symbol, Czech name).
# An undirected graph only gets the rows without ⁺/⁻, the directed ones would just repeat them.
_CHARACTERISTICS = [
    ("successors", "U⁺", "výstupní okolí (následníci)"),
    ("predecessors", "U⁻", "vstupní okolí (předchůdci)"),
    ("neighbours", "U", "okolí (sousedé)"),
    ("out_edges", "H⁺", "výstupní hrany"),
    ("in_edges", "H⁻", "vstupní hrany"),
    ("incident_edges", "H", "incidentní hrany"),
    ("out_degree", "δ⁺", "výstupní stupeň"),
    ("in_degree", "δ⁻", "vstupní stupeň"),
    ("degree", "δ", "stupeň"),
]

# Matrices in the order of the lecture: (English name, Czech name). Graph.<name>_matrix() builds each one.
MATRICES = [
    ("adjacency", "matice sousednosti"),
    ("signed", "znaménková matice"),
    ("incidence", "matice incidence"),
    ("incident_edges", "tabulka incidentních hran"),
    ("length", "matice délek"),
    ("distance", "matice vzdáleností"),
    ("predecessor", "matice předchůdců"),
    ("reachability", "matice dosažitelnosti"),
]

# Powers of the adjacency matrix in the markdown output: A² and A³.
POWERS = (2, 3)


class Graph:
    nodes: dict[str, Node]
    slots: list[str | None]
    edges: list[Edge]
    root: str | None
    
    def __init__(self, statements: Iterable[Edge | Node]) -> None:
        self.nodes = {}
        self.slots = []
        self.edges = []
        for s in statements:
            if isinstance(s, Edge):
                self.edges.append(s)
                self._link(s)
            elif s.name == PLACEHOLDER:
                self.slots.append(None)
            else:
                self.nodes[s.name] = s
                self.slots.append(s.name)
        # A placeholder makes the input a binary tree, the root is its first node.
        self.root = None
        if None in self.slots:
            self.root = self.slots[0]
            self._build_tree()

    #Graph attributes

    @cached_property
    def is_weighted(self) -> bool: # ohodnocený
        return any(x.weight is not None for x in (*self.nodes.values(), *self.edges))

    
    @cached_property 
    def is_directed(self) -> bool: # orientovaný
        return any(edge.directed for edge in self.edges)

    @cached_property
    def is_mixed(self) -> bool: # smíšený
        return self.is_directed and not all(edge.directed for edge in self.edges)

    @cached_property
    def is_continuous(self) -> Continuity: # souvislý
        # An empty graph has no pair of nodes to disconnect, so it counts as continuous.
        if not self.nodes:
            return Continuity.create_unoriented(True)
        start = next(iter(self.nodes))

        if not self.is_directed:
            return Continuity.create_unoriented(self._reaches_all(start, lambda n: n.out_edges))

        # Weak: continuous when edge directions are ignored.
        if not self._reaches_all(start, lambda n: n.out_edges + n.in_edges):
            return Continuity.create_oriented(False)

        # Strong: start reaches every node and every node reaches start.
        strong = self._reaches_all(start, lambda n: n.out_edges) and self._reaches_all(start, lambda n: n.in_edges)
        return Continuity.create_oriented(True, OrientationStrength.STRONG if strong else OrientationStrength.WEAK)
    
    @cached_property
    def is_plain(self) -> bool: # prostý
        return not self.parallel_edges
    
    @cached_property
    def is_simple(self) -> bool: # jednoduchý
        return self.is_plain and not self.loops

    @cached_property
    def is_planar(self) -> bool: # rovinný
        # Kuratowski: planar iff it contains no subdivision of K5 or K3,3.
        # Direction, loops and parallel edges don't affect planarity, so check the simple undirected skeleton.
        adj = self._skeleton()
        self._reduce(adj)
        return not any(self._has_kuratowski(component) for component in self._components(adj))
    
    @cached_property
    def is_finite(self)->bool: # konečný
        return True # Sinec we always have finite nodes and edges in file :D
        # maybe if we added infinite input via console 
    
    @cached_property
    def is_complete(self) -> bool: # úplný
        for name, node in self.nodes.items():
            # Other ends of the node's outgoing edges; loops are not neighbours.
            neighbours = {edge.target if edge.source == name else edge.source for edge in node.out_edges}
            neighbours.discard(name)
            # One missing neighbour is evidence of incompleteness.
            if len(neighbours) != len(self.nodes) - 1:
                return False
        return True
    
    @cached_property
    def is_regular(self) -> bool: # regulární
        # Every node has the same out-degree and the same in-degree. Undirected edges are in both
        # lists, so for an undirected graph this is simply "every node has the same degree".
        # A loop is in each list of its node twice when undirected, so it counts 2 towards the degree.
        return len({(len(node.out_edges), len(node.in_edges)) for node in self.nodes.values()}) <= 1
    
    
    @cached_property
    def is_bipartite(self) -> bool:  # bipartitní
        # A loop joins a node to itself, so its two ends can never get different colours.
        if any(edge.source == edge.target for edge in self.edges):
            return False
        # Direction and parallel edges don't matter, so 2-colour the simple undirected skeleton.
        adj = self._skeleton()
        colour: dict[str, bool] = {}
        # Start from every uncoloured node so disconnected graphs are covered too.
        for start in adj:
            if start in colour:
                continue
            colour[start] = False
            stack = [start]
            while stack:
                v = stack.pop()
                for u in adj[v]:
                    if u not in colour:
                        colour[u] = not colour[v]
                        stack.append(u)
                    elif colour[u] == colour[v]:
                        return False  # odd cycle
        return True

    @cached_property
    def is_discrete(self) -> bool: # diskrétní
        return not self.edges

    # Node and edge lists, by name: nodes in declaration order, edges in file order.

    @cached_property
    def isolated_nodes(self) -> list[str]: # izolované uzly
        return [name for name, node in self.nodes.items() if node.degree == 0]

    @cached_property
    def loops(self) -> list[str]: # smyčky
        return [name for name, edge in zip(self.edge_names, self.edges) if edge.source == edge.target]

    @cached_property
    def parallel_edges(self) -> list[list[str]]: # násobné hrany
        """Groups of edges between the same two nodes, each edge in its group parallel to another one.

        Same direction is parallel, opposite directions are not. An undirected edge goes both ways,
        so it is parallel to any edge between the same two nodes.
        """
        groups: dict[frozenset[str], list[tuple[str, Edge]]] = {}
        for name, edge in zip(self.edge_names, self.edges):
            groups.setdefault(frozenset((edge.source, edge.target)), []).append((name, edge))
        result = []
        for group in groups.values():
            names = [name for name, edge in group
                     if any(other is not edge and self._transitions(edge) & self._transitions(other)
                            for _, other in group)]
            if names:
                result.append(names)
        return result

    def end_nodes(self, start: str) -> list[str]: # koncové uzly
        """Dead ends when walking from the chosen start node: the nodes reachable from start
        with no successor, or with a single neighbour, so the only way on is back.

        A directed sink and an undirected leaf are both end nodes. The start node never is.
        """
        reachable = self._reachable(start, lambda n: n.out_edges)
        return [name for name, node in self.nodes.items()
                if name in reachable and name != start and (not node.successors or len(node.neighbours) == 1)]

    def symmetrization(self) -> Graph: # symetrizace
        """sym(G): the same nodes and edges, every edge undirected. Loops and parallel edges stay,
        and every edge keeps its name and weight."""
        nodes = []
        for name, original in self.nodes.items():
            node = Node(name=name, raw_weight=None)
            node.weight = original.weight
            nodes.append(node)
        edges = []
        for name, original in zip(self.edge_names, self.edges):
            edge = Edge(source=original.source, target=original.target, directed=False, label=name, raw_weight=None)
            edge.weight = original.weight
            edges.append(edge)
        return Graph([*nodes, *edges])

    @cached_property
    def edge_names(self) -> list[str]:
        """Name of every edge, in the order of self.edges: its label, or h{position} when it has none.

        A generated name skips numbers whose name a label already uses, so it never clashes with a label.
        """
        taken = {edge.label for edge in self.edges if edge.label is not None}
        names = []
        for position, edge in enumerate(self.edges, start=1):
            name = edge.label
            if name is None:
                while f"h{position}" in taken:
                    position += 1
                name = f"h{position}"
                taken.add(name)
            names.append(name)
        return names

    # Matrices. Rows and columns are labelled: nodes in declaration order, edges by edge_names.

    def adjacency_matrix(self) -> Matrix: # matice sousednosti
        """A[i][j] = number of edges from i to j. An undirected edge goes both ways, a loop counts once."""
        matrix = Matrix.filled(self.nodes, self.nodes)
        for edge in self.edges:
            matrix[edge.source, edge.target] += 1
            if not edge.directed and edge.source != edge.target:
                matrix[edge.target, edge.source] += 1
        return matrix

    def signed_matrix(self) -> Matrix: # znaménková matice
        """Undirected graph: 1 when the nodes are adjacent, 0 otherwise.

        Directed (or mixed) graph: Z[i][j] = "+" for an edge i -> j, "-" for an edge j -> i,
        "±" for edges both ways, 0 for none. An undirected edge goes both ways, so does a loop.
        """
        adjacency = self.adjacency_matrix()
        if not self.is_directed:
            return Matrix(adjacency.rows, adjacency.cols, [[int(v > 0) for v in row] for row in adjacency.data])
        signs = {(True, True): "±", (True, False): "+", (False, True): "-", (False, False): 0}
        matrix = Matrix.filled(self.nodes, self.nodes)
        for i in self.nodes:
            for j in self.nodes:
                matrix[i, j] = signs[adjacency[i, j] > 0, adjacency[j, i] > 0]
        return matrix

    def incidence_matrix(self) -> Matrix: # matice incidence
        """I[u][h]: a directed edge has 1 at its start and -1 at its end, an undirected one 1 at both ends.

        A loop gets 2, directed or not (as in the lecture).
        """
        matrix = Matrix.filled(self.nodes, self.edge_names)
        for name, edge in zip(self.edge_names, self.edges):
            if edge.source == edge.target:
                matrix[edge.source, name] = 2
            else:
                matrix[edge.source, name] = 1
                matrix[edge.target, name] = -1 if edge.directed else 1
        return matrix

    def incident_edges_matrix(self) -> Matrix: # tabulka incidentních hran
        """For every node: IN = incoming edges H⁻, OUT = outgoing edges H⁺, incidence = IN ∪ OUT.

        An undirected edge is in both IN and OUT, so for an undirected graph all three columns are the same.
        """
        data = [[self._edge_set(node.in_edges), self._edge_set(node.out_edges),
                 self._edge_set(node.in_edges + node.out_edges)] for node in self.nodes.values()]
        return Matrix(list(self.nodes), ["IN", "OUT", "incidence"], data)

    def length_matrix(self) -> Matrix: # matice délek
        """D[i][j] = weight of the edge from i to j, ∞ when there is none. The diagonal is 0, loops don't count.

        Only for a graph with edge weights. Of parallel edges the shortest counts, an edge without a weight has length 1.
        """
        if not self.has_matrix("length"):
            raise ValueError("the length matrix needs a graph with edge weights")
        return self._lengths()

    def distance_matrix(self) -> Matrix: # matice vzdáleností
        """D[i][j] = length of the shortest path from i to j, ∞ when j can't be reached. The diagonal is 0.

        Floyd–Warshall over the length matrix: for every node k, try going i -> k -> j.
        Works without weights too, then every edge has length 1 and it counts the edges.
        """
        matrix = self._lengths()
        d = matrix.data
        n = len(d)
        for k in range(n):
            for i in range(n):
                for j in range(n):
                    d[i][j] = min(d[i][j], d[i][k] + d[k][j])
        return matrix

    def predecessor_matrix(self) -> Matrix: # matice předchůdců
        """P[i][j] = i when an edge leads from i to j (i is j's predecessor), "-" otherwise.

        An undirected edge goes both ways.
        """
        matrix = Matrix.filled(self.nodes, self.nodes, "-")
        for edge in self.edges:
            matrix[edge.source, edge.target] = edge.source
            if not edge.directed:
                matrix[edge.target, edge.source] = edge.target
        return matrix

    def _lengths(self) -> Matrix:
        """The length matrix without the check for edge weights."""
        matrix = Matrix.filled(self.nodes, self.nodes, INF)
        for name in self.nodes:
            matrix[name, name] = 0
        for edge in self.edges:
            if edge.source == edge.target:
                continue
            length = 1 if edge.weight is None else edge.weight
            pairs = [(edge.source, edge.target)]
            if not edge.directed:
                pairs.append((edge.target, edge.source))
            for a, b in pairs:
                matrix[a, b] = min(matrix[a, b], length)
        return matrix

    def reachability_matrix(self) -> Matrix: # matice dosažitelnosti
        """R[i][j] = 1 when a walk leads from i to j, else 0: the non-zero entries of A⁰ + A¹ + … + Aⁿ⁻¹.

        A⁰ is the identity, so every node reaches itself.
        """
        a = self.adjacency_matrix()
        power = total = a ** 0
        for _ in range(len(self.nodes) - 1):
            power = power @ a
            total = total + power
        total.data = [[int(v > 0) for v in row] for row in total.data]
        return total

    def has_matrix(self, name: str) -> bool:
        """False when the matrix makes no sense for this graph: the length matrix needs edge weights."""
        if name == "length":
            return any(edge.weight is not None for edge in self.edges)
        return True

    def matrix(self, name: str) -> Matrix:
        """The matrix by its English name from MATRICES, e.g. "adjacency"."""
        return getattr(self, f"{name}_matrix")()

    def formal_notation(self, name: str = "G") -> str:
        """G = (U, H, ρ): the nodes, the edges and the incidence mapping, plus the weights w when weighted."""
        lines = [
            f"{name} = (U, H, ρ, w)" if self.is_weighted else f"{name} = (U, H, ρ)",
            f"U = {self._set(self.nodes)}",
            f"H = {self._set(self.edge_names)}",
        ]
        # A directed edge maps to an ordered pair (start, end), an undirected one to an unordered pair.
        for name, edge in zip(self.edge_names, self.edges):
            pair = f"({edge.source}, {edge.target})" if edge.directed else f"[{edge.source}, {edge.target}]"
            lines.append(f"ρ({name}) = {pair}")
        for name, element in (*self.nodes.items(), *zip(self.edge_names, self.edges)):
            if element.weight is not None:
                lines.append(f"w({name}) = {element.weight}")
        return "\n".join(lines) + "\n"

    def properties(self) -> list[tuple[str, str, str]]:
        """(English name, Czech name, value) of every graph property, in the order of the assignment."""
        return [(en, cz, self._describe(getattr(self, attr))) for attr, en, cz in _PROPERTIES]

    def lists(self, start: str | None = None) -> list[tuple[str, str, str]]:
        """(English name, Czech name, value) of the node and edge lists. Start and end nodes only when start is chosen."""
        rows = [
            ("isolated nodes", "izolované uzly", self._set(self.isolated_nodes)),
            ("loops", "smyčky", self._set(self.loops)),
            ("parallel edges", "násobné hrany", ", ".join(map(self._set, self.parallel_edges)) or "∅"),
        ]
        if start is not None:
            rows += [
                ("start node", "počáteční uzel", start),
                ("end nodes", "koncové uzly", self._set(self.end_nodes(start))),
            ]
        return rows

    def report(self, start: str | None = None) -> str:
        """The properties and the lists as aligned console lines."""
        rows = [(f"{en} ({cz})", value) for en, cz, value in self.properties() + self.lists(start)]
        width = max(len(label) for label, _ in rows)
        return "\n".join(f"{label:<{width}}  {value}" for label, value in rows) + "\n"

    def characteristics(self, name: str) -> list[tuple[str, str]]:
        """('U⁺(A) = {B, D}', Czech name) of every characteristic of the node, in the order of the lecture."""
        node = self.nodes[name]
        rows = []
        for attr, symbol, cz in _CHARACTERISTICS:
            if not self.is_directed and symbol[-1] in "⁺⁻":
                continue
            value = getattr(node, attr)
            if isinstance(value, set):
                # Sets are unordered, list the nodes in declaration order.
                value = self._set(n for n in self.nodes if n in value)
            elif isinstance(value, list):
                value = self._edge_set(value)
            rows.append((f"{symbol}({name}) = {value}", cz))
        return rows

    def node_report(self, name: str) -> str:
        """The characteristics of the node as aligned console lines."""
        rows = self.characteristics(name)
        width = max(len(formula) for formula, _ in rows)
        return "\n".join(f"{formula:<{width}}  {cz}" for formula, cz in rows) + "\n"

    def output(self, path: Path, name: str, start: str | None = None, powers: Iterable[int] = POWERS):
        path.parent.mkdir(parents=True, exist_ok=True)
        text = self.to_mermaid(str(name)) + "\n" + self.to_markdown_table(start)
        if self.is_directed:
            text += f"\n### symmetrization (symetrizace)\n\n```\n{self.symmetrization().formal_notation('sym(G)')}```\n"
        path.write_text(text + self.to_markdown_matrices(powers), encoding="utf-8")

    def to_markdown_table(self, start: str | None = None) -> str:
        lines = ["| Property | Vlastnost | Value |", "| --- | --- | --- |"]
        lines += [f"| {en} | {cz} | {value} |" for en, cz, value in self.properties() + self.lists(start)]
        return "\n".join(lines) + "\n"

    def to_markdown_matrices(self, powers: Iterable[int] = POWERS) -> str:
        """Every matrix that makes sense for the graph, the powers of the adjacency matrix right after it."""
        parts = []
        for en, cz in MATRICES:
            if not self.has_matrix(en):
                continue
            matrix = self.matrix(en)
            parts.append(f"\n### {en} ({cz})\n\n{matrix.to_markdown()}")
            if en == "adjacency":
                parts += [f"\n### adjacency, power {k} ({cz}, mocnina {k})\n\n{(matrix ** k).to_markdown()}"
                          for k in powers]
        return "".join(parts)

    def to_mermaid(self, title: str) -> str:
        # Node names are arbitrary strings, so they get safe generated ids
        # and are only ever written inside quoted labels.
        ids = {name: f"n{i}" for i, name in enumerate(self.nodes)}

        lines = ["```mermaid", "---", f"title: {json.dumps(title)}", "---", "flowchart"]
        for name, node in self.nodes.items():
            lines.append(f'{ids[name]}["{self._escape(self._caption(name, node.weight))}"]')
        for edge in self.edges:
            arrow = "-->" if edge.directed else "---"
            caption = self._caption(edge.label, edge.weight)
            if caption:
                arrow += f'|"{self._escape(caption)}"|'
            lines.append(f"{ids[edge.source]} {arrow} {ids[edge.target]}")
        lines.append("```")
        return "\n".join(lines) + "\n"

    def _skeleton(self) -> dict[str, set[str]]:
        """Undirected adjacency map without loops and parallel edges (a fresh copy each call)."""
        adj: dict[str, set[str]] = {name: set() for name in self.nodes}
        for edge in self.edges:
            if edge.source != edge.target:
                adj[edge.source].add(edge.target)
                adj[edge.target].add(edge.source)
        return adj

    def _reaches_all(self, start: str, edges_of: Callable[[Node], list[Edge]]) -> bool:
        """True if every node is reachable from start, following edges_of(node)."""
        return len(self._reachable(start, edges_of)) == len(self.nodes)

    def _reachable(self, start: str, edges_of: Callable[[Node], list[Edge]]) -> set[str]:
        """DFS from start, following edges_of(node). The visited nodes, start included."""
        seen = {start}
        stack = [start]
        while stack:
            name = stack.pop()
            for edge in edges_of(self.nodes[name]):
                # The edge's other end: works for out_edges, in_edges and undirected edges alike.
                other = edge.target if edge.source == name else edge.source
                if other not in seen:
                    seen.add(other)
                    stack.append(other)
        return seen

    @staticmethod
    def _reduce(adj: dict[str, set[str]]) -> None:
        """Drop nodes of degree <= 1 and smooth out nodes of degree 2, in place.

        Kuratowski subgraphs only branch at nodes of degree >= 3, so neither step changes planarity.
        """
        queue = list(adj)
        while queue:
            v = queue.pop()
            if v not in adj or len(adj[v]) > 2:
                continue
            neighbours = adj.pop(v)
            for u in neighbours:
                adj[u].discard(v)
                queue.append(u)
            if len(neighbours) == 2:
                # Replace the path u - v - w with the edge u - w (a no-op if it already exists).
                u, w = neighbours
                adj[u].add(w)
                adj[w].add(u)

    @staticmethod
    def _components(adj: dict[str, set[str]]) -> list[dict[str, set[str]]]:
        """Split an undirected adjacency map into its connected components."""
        components = []
        seen: set[str] = set()
        for start in adj:
            if start in seen:
                continue
            seen.add(start)
            stack, members = [start], {start}
            while stack:
                for other in adj[stack.pop()]:
                    if other not in seen:
                        seen.add(other)
                        members.add(other)
                        stack.append(other)
            components.append({v: adj[v] for v in members})
        return components

    @staticmethod
    def _has_kuratowski(adj: dict[str, set[str]]) -> bool:
        """True if the simple connected graph contains a subdivision of K5 or K3,3."""
        n = len(adj)
        if n < 5:
            return False
        # Euler's formula: a planar simple graph has at most 3n - 6 edges.
        if sum(map(len, adj.values())) // 2 > 3 * n - 6:
            return True

        # K5: five branch nodes of degree >= 4, every pair joined by a path.
        candidates = [v for v in adj if len(adj[v]) >= 4]
        for branch in combinations(candidates, 5):
            if Graph._joins(adj, branch, combinations(branch, 2)):
                return True

        # K3,3: six branch nodes split into two sides, every cross pair joined by a path.
        for branch in combinations(adj, 6):
            first, rest = branch[0], branch[1:]
            for pair in combinations(rest, 2):
                side_a = (first, *pair)
                side_b = [v for v in rest if v not in pair]
                if Graph._joins(adj, branch, [(a, b) for a in side_a for b in side_b]):
                    return True
        return False

    @staticmethod
    def _joins(adj: dict[str, set[str]], branch: Iterable[str], pairs: Iterable[tuple[str, str]]) -> bool:
        """True if every pair can be joined by a path avoiding the other branch nodes, no two paths sharing a node."""
        # A direct edge is always the best path: it has no inner node and no other path can use it.
        return Graph._route(adj, [(a, b) for a, b in pairs if b not in adj[a]], set(branch))

    @staticmethod
    def _route(adj: dict[str, set[str]], pairs: list[tuple[str, str]], used: set[str]) -> bool:
        """Backtracking: join every pair with a path, no two paths sharing an inner node.

        used holds the branch nodes and the inner nodes of the paths routed so far.
        """
        if not pairs:
            return True
        # Each path leaving a branch node needs its own free neighbour, give up once one runs short.
        needed = Counter(v for pair in pairs for v in pair)
        if any(sum(u not in used for u in adj[v]) < count for v, count in needed.items()):
            return False
        (a, b), rest = pairs[0], pairs[1:]
        # The generator keeps the current path's inner nodes in used while the rest is routed.
        return any(Graph._route(adj, rest, used) for _ in Graph._paths(adj, [a], b, used))

    @staticmethod
    def _paths(adj: dict[str, set[str]], path: list[str], target: str, used: set[str]) -> Iterator[None]:
        """Yield once per chordless extension of path to target whose new inner nodes are not in used.

        A path with a chord can be shortcut to one with fewer inner nodes, which is never worse,
        so only chordless paths are tried. While a path is yielded its inner nodes are in used.
        """
        current = path[-1]
        if target in adj[current]:
            # Going anywhere else would leave current - target as a chord.
            yield
            return
        for other in adj[current]:
            if other in used or any(other in adj[p] for p in path[:-1]):
                continue
            used.add(other)
            path.append(other)
            yield from Graph._paths(adj, path, target, used)
            path.pop()
            used.discard(other)



    def _build_tree(self) -> None:
        """Binary tree input: the nodes are in heap order, the children of slot i are slots 2i + 1 and 2i + 2.

        Every parent gets an undirected edge to each child, left child first. None marks an empty slot.
        """
        for i, parent in enumerate(self.slots):
            if parent is None:
                continue
            for child in self.slots[2 * i + 1:2 * i + 3]:
                if child is not None:
                    edge = Edge(source=parent, target=child, directed=False, raw_weight=None, label=None)
                    self.edges.append(edge)
                    self._link(edge)

    def _link(self, edge: Edge) -> None:
        """Register the edge on its endpoints (the grammar guarantees they are declared)."""
        source, target = self.nodes[edge.source], self.nodes[edge.target]
        source.out_edges.append(edge)
        target.in_edges.append(edge)
        if not edge.directed:
            target.out_edges.append(edge)
            source.in_edges.append(edge)


    @staticmethod
    def _transitions(edge: Edge) -> set[tuple[str, str]]:
        """The (from, to) pairs the edge allows: one when directed, both ways when undirected."""
        transitions = {(edge.source, edge.target)}
        if not edge.directed:
            transitions.add((edge.target, edge.source))
        return transitions

    @staticmethod
    def _escape(text: str) -> str:
        for char, code in _ESCAPES.items():
            text = text.replace(char, code)
        return text

    @staticmethod
    def _describe(value: bool | Continuity) -> str:
        """'yes' / 'no', continuity of a directed graph also says how strongly: 'yes (strong)'."""
        if isinstance(value, Continuity):
            text = Graph._describe(value.is_continuous)
            if value.orientation_strength is not None:
                text += f" ({value.orientation_strength.value})"
            return text
        return "yes" if value else "no"

    def _edge_set(self, edges: Iterable[Edge]) -> str:
        """'{h1, h3}': the edges by name in file order, each once. Compared by identity, parallel edges are equal."""
        ids = {id(edge) for edge in edges}
        return self._set(n for edge, n in zip(self.edges, self.edge_names) if id(edge) in ids)

    @staticmethod
    def _set(names: Iterable[str]) -> str:
        """'{A, B}', or '∅' when there are no names."""
        text = ", ".join(names)
        return f"{{{text}}}" if text else "∅"

    @staticmethod
    def _caption(name: str | None, weight) -> str:
        """'name : weight' with missing parts left out, '' if both are missing."""
        return " : ".join(str(p) for p in (name, weight) if p is not None)
    
