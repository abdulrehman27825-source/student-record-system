import pytest

from dsa.bst import AVLTree, BinarySearchTree
from dsa.types import KeyNotFoundError, UnderflowError


def test_bst_insert_traversals_range_and_delete() -> None:
    bst: BinarySearchTree[str] = BinarySearchTree()
    assert bst.is_empty()
    assert bst.height() == 0
    with pytest.raises(UnderflowError):
        bst.min_node()
    with pytest.raises(UnderflowError):
        bst.max_node()

    entries = [
        (3.5, "S1"),
        (2.8, "S2"),
        (3.9, "S3"),
        (3.5, "S4"),  # duplicate key
        (3.1, "S5"),
    ]
    for gpa, sid in entries:
        bst.insert(gpa, sid)

    assert len(bst) == 5
    assert bst.min_node() == (2.8, ["S2"])
    assert bst.max_node() == (3.9, ["S3"])
    assert bst.inorder() == ["S2", "S5", "S1", "S4", "S3"]
    assert len(bst.preorder()) == 5
    assert len(bst.postorder()) == 5
    assert bst.level_order()[0] == "S1"

    found, comps = bst.search(3.5)
    assert found == ["S1", "S4"]
    assert comps >= 1

    in_range, visited = bst.range_query(3.0, 3.6)
    assert in_range == ["S5", "S1", "S4"]
    assert visited >= 1

    removed = bst.delete(3.5)
    assert removed == ["S1", "S4"]
    assert bst.search(3.5)[0] == []

    with pytest.raises(KeyNotFoundError):
        bst.delete(9.9)
    with pytest.raises(ValueError):
        bst.range_query(4.0, 2.0)


def test_avl_stays_balanced_on_sorted_input() -> None:
    avl: AVLTree[int] = AVLTree()
    for i in range(1, 32):
        avl.insert(i, i)
    assert avl.height() <= 6
    assert avl.inorder() == list(range(1, 32))
