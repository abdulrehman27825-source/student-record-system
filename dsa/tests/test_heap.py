import pytest

from dsa.heap import MaxHeap, MinHeap, heap_sort
from dsa.types import UnderflowError


def test_min_max_heap_and_top_n() -> None:
    min_h: MinHeap[int] = MinHeap()
    with pytest.raises(UnderflowError):
        min_h.extract()
    with pytest.raises(UnderflowError):
        min_h.peek()

    for val in [5, 1, 9, 3, 7]:
        min_h.insert(val)
    assert min_h.peek() == 1
    assert [min_h.extract() for _ in range(5)] == [1, 3, 5, 7, 9]

    students = [
        {"name": "A", "cgpa": 3.2},
        {"name": "B", "cgpa": 3.95},
        {"name": "C", "cgpa": 3.7},
        {"name": "D", "cgpa": 3.85},
    ]
    max_h: MaxHeap[dict[str, object]] = MaxHeap(key_fn=lambda s: s["cgpa"])
    max_h.heapify(students)
    top2 = max_h.top_n(2)
    assert [s["name"] for s in top2] == ["B", "D"]
    assert len(max_h) == 4  # non-mutating top_n

    assert heap_sort([4, 2, 7, 1, 3]) == [1, 2, 3, 4, 7]
    assert heap_sort([4, 2, 7, 1, 3], reverse=True) == [7, 4, 3, 2, 1]
