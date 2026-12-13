from typing import Any

from dsa.heap import MinHeap
from dsa.queue import LinkedQueue
from dsa.stack import ArrayStack


class AdjacencyListGraph:
    """Directed or undirected weighted graph using adjacency lists.

    Used in SRMS for course prerequisite DAG validation, topological ordering,
    BFS/DFS traversal, and optional shortest-path calculation (Dijkstra).
    """

    def __init__(self, directed: bool = True) -> None:
        self._directed = directed
        self._adj: dict[str, list[tuple[str, float]]] = {}

    def add_vertex(self, vertex: str) -> None:
        if vertex not in self._adj:
            self._adj[vertex] = []

    def add_edge(self, u: str, v: str, weight: float = 1.0) -> None:
        """Add edge u -> v (and v -> u if undirected)."""
        self.add_vertex(u)
        self.add_vertex(v)
        if all(neighbor != v for neighbor, _ in self._adj[u]):
            self._adj[u].append((v, weight))
        if not self._directed:
            if all(neighbor != u for neighbor, _ in self._adj[v]):
                self._adj[v].append((u, weight))

    def vertices(self) -> list[str]:
        return list(self._adj.keys())

    def neighbors(self, vertex: str) -> list[tuple[str, float]]:
        return list(self._adj.get(vertex, []))

    def bfs(self, start: str) -> list[str]:
        """Breadth-first traversal starting at `start` using manual LinkedQueue."""
        if start not in self._adj:
            return []
        visited: set[str] = {start}
        order: list[str] = []
        queue: LinkedQueue[str] = LinkedQueue()
        queue.enqueue(start)

        while not queue.is_empty():
            curr = queue.dequeue()
            order.append(curr)
            for neighbor, _ in self._adj[curr]:
                if neighbor not in visited:
                    visited.add(neighbor)
                    queue.enqueue(neighbor)
        return order

    def dfs(self, start: str) -> list[str]:
        """Iterative depth-first traversal starting at `start` using manual ArrayStack."""
        if start not in self._adj:
            return []
        visited: set[str] = set()
        order: list[str] = []
        stack: ArrayStack[str] = ArrayStack()
        stack.push(start)

        while not stack.is_empty():
            curr = stack.pop()
            if curr in visited:
                continue
            visited.add(curr)
            order.append(curr)
            # Push neighbors in reverse so first-listed neighbor is visited first
            neighbors = self._adj[curr]
            for idx in range(len(neighbors) - 1, -1, -1):
                nxt = neighbors[idx][0]
                if nxt not in visited:
                    stack.push(nxt)
        return order

    def has_cycle(self) -> bool:
        """Detect cycles in a directed graph using 3-color DFS (0=unvisited, 1=visiting, 2=done)."""
        if not self._directed:
            return False
        state: dict[str, int] = {v: 0 for v in self._adj}

        def _visit(node: str) -> bool:
            state[node] = 1
            for nxt, _ in self._adj[node]:
                if state[nxt] == 1:
                    return True
                if state[nxt] == 0 and _visit(nxt):
                    return True
            state[node] = 2
            return False

        for vertex in self._adj:
            if state[vertex] == 0 and _visit(vertex):
                return True
        return False

    def topological_sort(self) -> list[str]:
        """Kahn's algorithm for topological ordering of a DAG using manual LinkedQueue."""
        if not self._directed:
            raise ValueError("Topological sort requires a directed graph.")
        in_degree: dict[str, int] = {v: 0 for v in self._adj}
        for u in self._adj:
            for v, _ in self._adj[u]:
                in_degree[v] = in_degree.get(v, 0) + 1

        queue: LinkedQueue[str] = LinkedQueue()
        for v, deg in in_degree.items():
            if deg == 0:
                queue.enqueue(v)

        order: list[str] = []
        while not queue.is_empty():
            u = queue.dequeue()
            order.append(u)
            for v, _ in self._adj[u]:
                in_degree[v] -= 1
                if in_degree[v] == 0:
                    queue.enqueue(v)

        if len(order) != len(self._adj):
            raise ValueError("Cycle detected: topological ordering does not exist.")
        return order

    def dijkstra(self, start: str) -> dict[str, float]:
        """Shortest path distances from `start` using our manual MinHeap."""
        if start not in self._adj:
            return {}
        dist: dict[str, float] = {v: float("inf") for v in self._adj}
        dist[start] = 0.0
        pq: MinHeap[tuple[float, str]] = MinHeap(key_fn=lambda item: item[0])
        pq.insert((0.0, start))

        while not pq.is_empty():
            curr_dist, u = pq.extract()
            if curr_dist > dist[u]:
                continue
            for v, weight in self._adj[u]:
                if weight < 0:
                    raise ValueError("Dijkstra does not support negative edge weights.")
                cand = curr_dist + weight
                if cand < dist[v]:
                    dist[v] = cand
                    pq.insert((cand, v))
        return dist

    def to_dict(self) -> dict[str, Any]:
        return {
            "directed": self._directed,
            "nodes": self.vertices(),
            "edges": [
                {"source": u, "target": v, "weight": w}
                for u, nbrs in self._adj.items()
                for v, w in nbrs
            ],
        }
