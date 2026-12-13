from dataclasses import dataclass
from typing import Any, Callable, Generic, TypeVar

from dsa.types import KeyNotFoundError, UnderflowError

T = TypeVar("T")


@dataclass
class DoublyLinkedNode(Generic[T]):
    """Node in a doubly linked list."""

    data: T
    prev: "DoublyLinkedNode[T] | None" = None
    next: "DoublyLinkedNode[T] | None" = None


class DoublyLinkedList(Generic[T]):
    """Manually implemented doubly linked list with O(1) head/tail operations."""

    def __init__(self, key_fn: Callable[[T], Any] | None = None) -> None:
        self._head: DoublyLinkedNode[T] | None = None
        self._tail: DoublyLinkedNode[T] | None = None
        self._size: int = 0
        self._key_fn: Callable[[T], Any] = key_fn or (
            lambda item: item.get("student_code") if isinstance(item, dict) else getattr(item, "student_code", item)
        )

    def __len__(self) -> int:
        return self._size

    def is_empty(self) -> bool:
        return self._size == 0

    def insert_front(self, data: T) -> None:
        """Insert at head in O(1) time."""
        node = DoublyLinkedNode(data=data, next=self._head)
        if self._head is not None:
            self._head.prev = node
        else:
            self._tail = node
        self._head = node
        self._size += 1

    def insert_back(self, data: T) -> None:
        """Insert at tail in O(1) time."""
        node = DoublyLinkedNode(data=data, prev=self._tail)
        if self._tail is not None:
            self._tail.next = node
        else:
            self._head = node
        self._tail = node
        self._size += 1

    def delete_front(self) -> T:
        """Remove and return head element in O(1) time."""
        if self._head is None:
            raise UnderflowError("Cannot delete_front from an empty DoublyLinkedList.")
        data = self._head.data
        self._head = self._head.next
        if self._head is not None:
            self._head.prev = None
        else:
            self._tail = None
        self._size -= 1
        return data

    def delete_back(self) -> T:
        """Remove and return tail element in O(1) time."""
        if self._tail is None:
            raise UnderflowError("Cannot delete_back from an empty DoublyLinkedList.")
        data = self._tail.data
        self._tail = self._tail.prev
        if self._tail is not None:
            self._tail.next = None
        else:
            self._head = None
        self._size -= 1
        return data

    def delete_by_id(self, student_id: Any) -> T:
        """Delete first matching node by key in O(n) time."""
        curr = self._head
        while curr is not None:
            if self._key_fn(curr.data) == student_id:
                if curr.prev is not None:
                    curr.prev.next = curr.next
                else:
                    self._head = curr.next
                if curr.next is not None:
                    curr.next.prev = curr.prev
                else:
                    self._tail = curr.prev
                self._size -= 1
                return curr.data
            curr = curr.next
        raise KeyNotFoundError(f"Student ID '{student_id}' not found in DoublyLinkedList.")

    def traverse_forward(self) -> list[T]:
        """Return elements from head to tail in O(n) time."""
        items: list[T] = []
        curr = self._head
        while curr is not None:
            items.append(curr.data)
            curr = curr.next
        return items

    def traverse_backward(self) -> list[T]:
        """Return elements from tail to head in O(n) time."""
        items: list[T] = []
        curr = self._tail
        while curr is not None:
            items.append(curr.data)
            curr = curr.prev
        return items
