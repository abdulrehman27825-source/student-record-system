from dataclasses import dataclass
from typing import Generic, TypeVar

from dsa.types import OverflowError, UnderflowError

T = TypeVar("T")


class CircularArrayQueue(Generic[T]):
    """FIFO Queue using a circular ring buffer (O(1) enqueue and dequeue)."""

    def __init__(self, initial_capacity: int = 8, fixed_capacity: bool = False) -> None:
        if initial_capacity < 1:
            raise ValueError("initial_capacity must be at least 1.")
        self._capacity: int = initial_capacity
        self._fixed_capacity: bool = fixed_capacity
        self._buffer: list[T | None] = [None] * self._capacity
        self._front: int = 0
        self._size: int = 0

    def is_empty(self) -> bool:
        return self._size == 0

    def size(self) -> int:
        return self._size

    def _resize(self, new_capacity: int) -> None:
        new_buffer: list[T | None] = [None] * new_capacity
        for i in range(self._size):
            idx = (self._front + i) % self._capacity
            new_buffer[i] = self._buffer[idx]
        self._buffer = new_buffer
        self._capacity = new_capacity
        self._front = 0

    def enqueue(self, item: T) -> None:
        """Add item to the rear of the queue in amortized O(1) time."""
        if self._size == self._capacity:
            if self._fixed_capacity:
                raise OverflowError("CircularArrayQueue capacity exceeded.")
            self._resize(self._capacity * 2)
        rear = (self._front + self._size) % self._capacity
        self._buffer[rear] = item
        self._size += 1

    def dequeue(self) -> T:
        """Remove and return front item in O(1) time."""
        if self.is_empty():
            raise UnderflowError("Cannot dequeue from an empty CircularArrayQueue.")
        item = self._buffer[self._front]
        self._buffer[self._front] = None
        self._front = (self._front + 1) % self._capacity
        self._size -= 1
        assert item is not None
        return item

    def front(self) -> T:
        """Return front item without removing it in O(1) time."""
        if self.is_empty():
            raise UnderflowError("Cannot inspect front of an empty CircularArrayQueue.")
        item = self._buffer[self._front]
        assert item is not None
        return item

    def to_list(self) -> list[T]:
        """Return items in FIFO order from front to rear."""
        items: list[T] = []
        for i in range(self._size):
            item = self._buffer[(self._front + i) % self._capacity]
            if item is not None:
                items.append(item)
        return items


@dataclass
class _QueueNode(Generic[T]):
    data: T
    next: "_QueueNode[T] | None" = None


class LinkedQueue(Generic[T]):
    """FIFO Queue backed by singly linked nodes with head and tail pointers."""

    def __init__(self) -> None:
        self._head: _QueueNode[T] | None = None
        self._tail: _QueueNode[T] | None = None
        self._size: int = 0

    def is_empty(self) -> bool:
        return self._size == 0

    def size(self) -> int:
        return self._size

    def enqueue(self, item: T) -> None:
        """Add item to rear in O(1) time."""
        node = _QueueNode(data=item)
        if self._tail is None:
            self._head = node
            self._tail = node
        else:
            self._tail.next = node
            self._tail = node
        self._size += 1

    def dequeue(self) -> T:
        """Remove and return front item in O(1) time."""
        if self._head is None:
            raise UnderflowError("Cannot dequeue from an empty LinkedQueue.")
        data = self._head.data
        self._head = self._head.next
        if self._head is None:
            self._tail = None
        self._size -= 1
        return data

    def front(self) -> T:
        """Inspect front item in O(1) time."""
        if self._head is None:
            raise UnderflowError("Cannot inspect front of an empty LinkedQueue.")
        return self._head.data

    def to_list(self) -> list[T]:
        """Return items in FIFO order."""
        items: list[T] = []
        curr = self._head
        while curr is not None:
            items.append(curr.data)
            curr = curr.next
        return items
