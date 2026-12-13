from dataclasses import dataclass
from typing import Generic, TypeVar

from dsa.types import OverflowError, UnderflowError

T = TypeVar("T")


class ArrayStack(Generic[T]):
    """LIFO Stack backed by a manual fixed/dynamic array buffer."""

    def __init__(self, max_capacity: int | None = None) -> None:
        if max_capacity is not None and max_capacity < 1:
            raise ValueError("max_capacity must be positive.")
        self._max_capacity = max_capacity
        self._items: list[T] = []

    def is_empty(self) -> bool:
        return len(self._items) == 0

    def size(self) -> int:
        return len(self._items)

    def push(self, item: T) -> None:
        """Push an element onto the stack in amortized O(1) time."""
        if self._max_capacity is not None and len(self._items) >= self._max_capacity:
            raise OverflowError("ArrayStack capacity exceeded.")
        self._items.append(item)

    def pop(self) -> T:
        """Pop and return the top element in O(1) time."""
        if self.is_empty():
            raise UnderflowError("Cannot pop from an empty ArrayStack.")
        return self._items.pop()

    def peek(self) -> T:
        """Return the top element without removing it in O(1) time."""
        if self.is_empty():
            raise UnderflowError("Cannot peek an empty ArrayStack.")
        return self._items[-1]

    def to_list(self) -> list[T]:
        """Return elements from bottom to top."""
        return list(self._items)


@dataclass
class _StackNode(Generic[T]):
    data: T
    next: "_StackNode[T] | None" = None


class LinkedStack(Generic[T]):
    """LIFO Stack backed by a singly linked chain (O(1) worst-case push/pop)."""

    def __init__(self) -> None:
        self._top: _StackNode[T] | None = None
        self._size: int = 0

    def is_empty(self) -> bool:
        return self._top is None

    def size(self) -> int:
        return self._size

    def push(self, item: T) -> None:
        """Push element onto top of stack in O(1) time."""
        self._top = _StackNode(data=item, next=self._top)
        self._size += 1

    def pop(self) -> T:
        """Pop and return top element in O(1) time."""
        if self._top is None:
            raise UnderflowError("Cannot pop from an empty LinkedStack.")
        data = self._top.data
        self._top = self._top.next
        self._size -= 1
        return data

    def peek(self) -> T:
        """Inspect top element in O(1) time."""
        if self._top is None:
            raise UnderflowError("Cannot peek an empty LinkedStack.")
        return self._top.data

    def to_list(self) -> list[T]:
        """Return elements from top to bottom."""
        items: list[T] = []
        curr = self._top
        while curr is not None:
            items.append(curr.data)
            curr = curr.next
        return items
