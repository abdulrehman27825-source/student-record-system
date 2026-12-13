from dataclasses import dataclass
from typing import Any, Generic, TypeVar

from dsa.queue import LinkedQueue
from dsa.types import KeyNotFoundError, UnderflowError

T = TypeVar("T")


@dataclass
class BSTNode(Generic[T]):
    """Node in a Binary Search Tree / AVL Tree."""

    key: Any
    records: list[T]
    left: "BSTNode[T] | None" = None
    right: "BSTNode[T] | None" = None
    height: int = 1


class BinarySearchTree(Generic[T]):
    """Binary Search Tree supporting duplicate keys (e.g., identical CGPAs) via node buckets."""

    def __init__(self) -> None:
        self._root: BSTNode[T] | None = None
        self._count: int = 0

    def __len__(self) -> int:
        return self._count

    def is_empty(self) -> bool:
        return self._root is None

    def insert(self, key: Any, record: T) -> None:
        """Insert (key, record) into BST in O(h) time."""
        self._root = self._insert_node(self._root, key, record)
        self._count += 1

    def _insert_node(self, node: BSTNode[T] | None, key: Any, record: T) -> BSTNode[T]:
        if node is None:
            return BSTNode(key=key, records=[record])
        if key < node.key:
            node.left = self._insert_node(node.left, key, record)
        elif key > node.key:
            node.right = self._insert_node(node.right, key, record)
        else:
            node.records.append(record)
        node.height = 1 + max(self._node_height(node.left), self._node_height(node.right))
        return node

    def search(self, key: Any) -> tuple[list[T], int]:
        """Search for key; returns (matching_records, comparisons)."""
        curr = self._root
        comparisons = 0
        while curr is not None:
            comparisons += 1
            if key == curr.key:
                return list(curr.records), comparisons
            comparisons += 1
            if key < curr.key:
                curr = curr.left
            else:
                curr = curr.right
        return [], comparisons

    def delete(self, key: Any) -> list[T]:
        """Delete node with `key` and return its stored records."""
        removed: list[T] = []

        def _delete(node: BSTNode[T] | None, target_key: Any) -> BSTNode[T] | None:
            nonlocal removed
            if node is None:
                raise KeyNotFoundError(f"Key '{target_key}' not found in BST.")
            if target_key < node.key:
                node.left = _delete(node.left, target_key)
            elif target_key > node.key:
                node.right = _delete(node.right, target_key)
            else:
                removed = list(node.records)
                if node.left is None:
                    return node.right
                if node.right is None:
                    return node.left
                successor = node.right
                while successor.left is not None:
                    successor = successor.left
                node.key = successor.key
                node.records = list(successor.records)
                node.right = _delete_min_key(node.right, successor.key)
            node.height = 1 + max(self._node_height(node.left), self._node_height(node.right))
            return node

        def _delete_min_key(node: BSTNode[T] | None, target_key: Any) -> BSTNode[T] | None:
            if node is None:
                return None
            if target_key < node.key:
                node.left = _delete_min_key(node.left, target_key)
            elif target_key > node.key:
                node.right = _delete_min_key(node.right, target_key)
            else:
                return node.right
            node.height = 1 + max(self._node_height(node.left), self._node_height(node.right))
            return node

        self._root = _delete(self._root, key)
        self._count -= len(removed)
        return removed

    @staticmethod
    def _node_height(node: BSTNode[T] | None) -> int:
        return node.height if node is not None else 0

    def height(self) -> int:
        """Return height of tree (0 for empty)."""
        return self._node_height(self._root)

    def min_node(self) -> tuple[Any, list[T]]:
        """Return minimum (key, records) in O(h) time."""
        if self._root is None:
            raise UnderflowError("BST is empty.")
        curr = self._root
        while curr.left is not None:
            curr = curr.left
        return curr.key, list(curr.records)

    def max_node(self) -> tuple[Any, list[T]]:
        """Return maximum (key, records) in O(h) time."""
        if self._root is None:
            raise UnderflowError("BST is empty.")
        curr = self._root
        while curr.right is not None:
            curr = curr.right
        return curr.key, list(curr.records)

    def inorder(self) -> list[T]:
        """Return records in ascending key order."""
        result: list[T] = []

        def _visit(node: BSTNode[T] | None) -> None:
            if node is None:
                return
            _visit(node.left)
            result.extend(node.records)
            _visit(node.right)

        _visit(self._root)
        return result

    def preorder(self) -> list[T]:
        result: list[T] = []

        def _visit(node: BSTNode[T] | None) -> None:
            if node is None:
                return
            result.extend(node.records)
            _visit(node.left)
            _visit(node.right)

        _visit(self._root)
        return result

    def postorder(self) -> list[T]:
        result: list[T] = []

        def _visit(node: BSTNode[T] | None) -> None:
            if node is None:
                return
            _visit(node.left)
            _visit(node.right)
            result.extend(node.records)

        _visit(self._root)
        return result

    def level_order(self) -> list[T]:
        """Breadth-first traversal using our manual LinkedQueue."""
        if self._root is None:
            return []
        result: list[T] = []
        queue: LinkedQueue[BSTNode[T]] = LinkedQueue()
        queue.enqueue(self._root)
        while not queue.is_empty():
            node = queue.dequeue()
            result.extend(node.records)
            if node.left is not None:
                queue.enqueue(node.left)
            if node.right is not None:
                queue.enqueue(node.right)
        return result

    def range_query(self, low: Any, high: Any) -> tuple[list[T], int]:
        """Return all records with low <= key <= high in O(k + h) time, plus visited node count."""
        if low > high:
            raise ValueError("low must be <= high for range_query.")
        result: list[T] = []
        nodes_visited = 0

        def _range(node: BSTNode[T] | None) -> None:
            nonlocal nodes_visited
            if node is None:
                return
            nodes_visited += 1
            if low < node.key:
                _range(node.left)
            if low <= node.key <= high:
                result.extend(node.records)
            if node.key < high:
                _range(node.right)

        _range(self._root)
        return result, nodes_visited

    def to_tree_dict(self) -> dict[str, Any] | None:
        """Serialize tree structure for DSA Lab visualization."""

        def _serialize(node: BSTNode[T] | None) -> dict[str, Any] | None:
            if node is None:
                return None
            return {
                "key": node.key,
                "count": len(node.records),
                "height": node.height,
                "left": _serialize(node.left),
                "right": _serialize(node.right),
            }

        return _serialize(self._root)


class AVLTree(BinarySearchTree[T]):
    """Self-balancing AVL Tree guaranteeing O(log n) search, insert, and delete."""

    def _balance_factor(self, node: BSTNode[T] | None) -> int:
        if node is None:
            return 0
        return self._node_height(node.left) - self._node_height(node.right)

    def _rotate_right(self, y: BSTNode[T]) -> BSTNode[T]:
        x = y.left
        assert x is not None
        t2 = x.right
        x.right = y
        y.left = t2
        y.height = 1 + max(self._node_height(y.left), self._node_height(y.right))
        x.height = 1 + max(self._node_height(x.left), self._node_height(x.right))
        return x

    def _rotate_left(self, x: BSTNode[T]) -> BSTNode[T]:
        y = x.right
        assert y is not None
        t2 = y.left
        y.left = x
        x.right = t2
        x.height = 1 + max(self._node_height(x.left), self._node_height(x.right))
        y.height = 1 + max(self._node_height(y.left), self._node_height(y.right))
        return y

    def _insert_node(self, node: BSTNode[T] | None, key: Any, record: T) -> BSTNode[T]:
        if node is None:
            return BSTNode(key=key, records=[record])
        if key < node.key:
            node.left = self._insert_node(node.left, key, record)
        elif key > node.key:
            node.right = self._insert_node(node.right, key, record)
        else:
            node.records.append(record)
            return node

        node.height = 1 + max(self._node_height(node.left), self._node_height(node.right))
        balance = self._balance_factor(node)

        if balance > 1 and node.left is not None and key < node.left.key:
            return self._rotate_right(node)
        if balance < -1 and node.right is not None and key > node.right.key:
            return self._rotate_left(node)
        if balance > 1 and node.left is not None and key > node.left.key:
            node.left = self._rotate_left(node.left)
            return self._rotate_right(node)
        if balance < -1 and node.right is not None and key < node.right.key:
            node.right = self._rotate_right(node.right)
            return self._rotate_left(node)
        return node
