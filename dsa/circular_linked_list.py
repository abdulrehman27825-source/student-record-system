from dataclasses import dataclass
from typing import Generic, TypeVar

from dsa.types import UnderflowError

T = TypeVar("T")


@dataclass
class CircularLinkedNode(Generic[T]):
    """Node in a circular singly linked list."""

    data: T
    next: "CircularLinkedNode[T] | None" = None


class CircularLinkedList(Generic[T]):
    """Circular linked list used for round-robin section/class rotation."""

    def __init__(self) -> None:
        self._tail: CircularLinkedNode[T] | None = None
        self._cursor: CircularLinkedNode[T] | None = None
        self._size: int = 0

    def __len__(self) -> int:
        return self._size

    def is_empty(self) -> bool:
        return self._size == 0

    def append(self, data: T) -> None:
        """Append element into the ring in O(1) time."""
        node = CircularLinkedNode(data=data)
        if self._tail is None:
            node.next = node
            self._tail = node
            self._cursor = node
        else:
            node.next = self._tail.next
            self._tail.next = node
            self._tail = node
        self._size += 1

    def rotate_next(self) -> T:
        """Advance round-robin pointer and return the next scheduled item in O(1) time."""
        if self._cursor is None:
            raise UnderflowError("Cannot rotate an empty CircularLinkedList.")
        current_data = self._cursor.data
        self._cursor = self._cursor.next
        return current_data

    def round_robin_schedule(self, turns: int) -> list[T]:
        """Simulate `turns` round-robin steps without mutating list membership."""
        if turns < 0:
            raise ValueError("turns must be non-negative.")
        if self._size == 0 or turns == 0:
            return []
        schedule: list[T] = []
        for _ in range(turns):
            schedule.append(self.rotate_next())
        return schedule

    def display_all(self) -> list[T]:
        """Return all elements once around the ring in O(n) time."""
        if self._tail is None:
            return []
        head = self._tail.next
        assert head is not None
        items: list[T] = []
        curr: CircularLinkedNode[T] | None = head
        for _ in range(self._size):
            assert curr is not None
            items.append(curr.data)
            curr = curr.next
        return items
