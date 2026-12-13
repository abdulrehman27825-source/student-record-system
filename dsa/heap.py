from typing import Any, Callable, Generic, TypeVar

from dsa.types import UnderflowError

T = TypeVar("T")


class _BaseHeap(Generic[T]):
    """Base binary heap using a dynamic array (no heapq)."""

    def __init__(
        self,
        key_fn: Callable[[T], Any] | None = None,
        is_max: bool = False,
    ) -> None:
        self._data: list[T] = []
        self._key_fn: Callable[[T], Any] = key_fn or (lambda x: x)
        self._is_max: bool = is_max
        self.comparisons: int = 0
        self.swaps: int = 0

    def __len__(self) -> int:
        return len(self._data)

    def is_empty(self) -> bool:
        return len(self._data) == 0

    def _has_higher_priority(self, a: T, b: T) -> bool:
        self.comparisons += 1
        ka, kb = self._key_fn(a), self._key_fn(b)
        return ka > kb if self._is_max else ka < kb

    def _swap(self, i: int, j: int) -> None:
        if i != j:
            self._data[i], self._data[j] = self._data[j], self._data[i]
            self.swaps += 1

    def _sift_up(self, index: int) -> None:
        while index > 0:
            parent = (index - 1) // 2
            if self._has_higher_priority(self._data[index], self._data[parent]):
                self._swap(index, parent)
                index = parent
            else:
                break

    def _sift_down(self, index: int) -> None:
        n = len(self._data)
        while True:
            best = index
            left = 2 * index + 1
            right = 2 * index + 2
            if left < n and self._has_higher_priority(self._data[left], self._data[best]):
                best = left
            if right < n and self._has_higher_priority(self._data[right], self._data[best]):
                best = right
            if best != index:
                self._swap(index, best)
                index = best
            else:
                break

    def insert(self, item: T) -> None:
        """Insert item into heap in O(log n) time."""
        self._data.append(item)
        self._sift_up(len(self._data) - 1)

    def peek(self) -> T:
        """Inspect root item in O(1) time."""
        if self.is_empty():
            raise UnderflowError("Cannot peek an empty heap.")
        return self._data[0]

    def extract(self) -> T:
        """Remove and return root item in O(log n) time."""
        if self.is_empty():
            raise UnderflowError("Cannot extract from an empty heap.")
        root = self._data[0]
        last = self._data.pop()
        if not self.is_empty():
            self._data[0] = last
            self._sift_down(0)
        return root

    def heapify(self, items: list[T]) -> None:
        """Build heap in-place from items in O(n) Floyd's heapify time."""
        self._data = list(items)
        for idx in range(len(self._data) // 2 - 1, -1, -1):
            self._sift_down(idx)

    def top_n(self, n: int) -> list[T]:
        """Extract up to n priority elements without mutating the original heap."""
        if n <= 0 or self.is_empty():
            return []
        clone = _BaseHeap(key_fn=self._key_fn, is_max=self._is_max)
        clone._data = list(self._data)
        result: list[T] = []
        limit = min(n, len(clone))
        for _ in range(limit):
            result.append(clone.extract())
        self.comparisons += clone.comparisons
        self.swaps += clone.swaps
        return result


class MinHeap(_BaseHeap[T]):
    """Binary Min-Heap (smallest key at root)."""

    def __init__(self, key_fn: Callable[[T], Any] | None = None) -> None:
        super().__init__(key_fn=key_fn, is_max=False)


class MaxHeap(_BaseHeap[T]):
    """Binary Max-Heap (largest key at root)."""

    def __init__(self, key_fn: Callable[[T], Any] | None = None) -> None:
        super().__init__(key_fn=key_fn, is_max=True)


def heap_sort(
    items: list[T],
    key_fn: Callable[[T], Any] | None = None,
    reverse: bool = False,
) -> list[T]:
    """Sort items using manual binary heap in O(n log n) time."""
    heap: _BaseHeap[T] = MaxHeap(key_fn=key_fn) if reverse else MinHeap(key_fn=key_fn)
    heap.heapify(items)
    ordered: list[T] = []
    while not heap.is_empty():
        ordered.append(heap.extract())
    return ordered
