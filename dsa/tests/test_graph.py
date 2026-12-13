import pytest

from dsa.graph import AdjacencyListGraph


def test_graph_traversals_topological_sort_and_cycle_detection() -> None:
    g = AdjacencyListGraph(directed=True)
    g.add_edge("CS-101", "CS-102")
    g.add_edge("CS-101", "CS-201")
    g.add_edge("CS-102", "CS-201")
    g.add_edge("CS-201", "CS-301")

    assert not g.has_cycle()
    assert g.bfs("CS-101") == ["CS-101", "CS-102", "CS-201", "CS-301"]
    dfs_order = g.dfs("CS-101")
    assert dfs_order[0] == "CS-101"
    assert set(dfs_order) == {"CS-101", "CS-102", "CS-201", "CS-301"}

    topo = g.topological_sort()
    assert topo.index("CS-101") < topo.index("CS-102")
    assert topo.index("CS-102") < topo.index("CS-201")
    assert topo.index("CS-201") < topo.index("CS-301")

    # Shortest path via Dijkstra
    distances = g.dijkstra("CS-101")
    assert distances["CS-301"] == 2.0

    # Introduce cycle
    g.add_edge("CS-301", "CS-101")
    assert g.has_cycle()
    with pytest.raises(ValueError):
        g.topological_sort()
