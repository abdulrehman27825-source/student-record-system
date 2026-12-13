from dataclasses import dataclass
from typing import Any, Callable, Generic, TypeVar

from dsa.types import InvalidIndexError, KeyNotFoundError

T = TypeVar("T")


@dataclass
class SinglyLinkedNode(Generic[T]):
    """Node in a singly linked list."""

    data: T
    next: "SinglyLinkedNode[T] | None" = None


class SinglyLinkedList(Generic[T]):
    """Manually implemented singly linked list tailored for student records."""

    def __init__(self, key_fn: Callable[[T], Any] | None = None) -> None:
        self._head: SinglyLinkedNode[T] | None = None
        self._size: int = 0
        self._key_fn: Callable[[T], Any] = key_fn or (
            lambda item: item.get("student_code") if isinstance(item, dict) else getattr(item, "student_code", item)
        )

    def is_empty(self) -> bool:
        return self._head is None

    def count_nodes(self) -> int:
        """Return node count in O(1) time (maintained counter)."""
        return self._size

    def insert_at_beginning(self, data: T) -> None:
        """Insert at head in O(1) time."""
        node = SinglyLinkedNode(data=data, next=self._head)
        self._head = node
        self._size += 1

    def insert_at_end(self, data: T) -> None:
        """Insert at tail in O(n) time."""
        node = SinglyLinkedNode(data=data)
        if self._head is None:
            self._head = node
            self._size += 1
            return
        curr = self._head
        while curr.next is not None:
            curr = curr.next
        curr.next = node
        self._size += 1

    def insert_at_position(self, position: int, data: T) -> None:
        """Insert at 0-based position in O(n) time."""
        if position < 0 or position > self._size:
            raise InvalidIndexError(f"Position {position} out of bounds for size {self._size}.")
        if position == 0:
            self.insert_at_beginning(data)
            return
        curr = self._head
        for _ in range(position - 1):
            assert curr is not None
            curr = curr.next
        assert curr is not None
        node = SinglyLinkedNode(data=data, next=curr.next)
        curr.next = node
        self._size += 1

    def search_by_student_id(self, student_id: Any) -> T | None:
        """Linearly search for a node matching student_id in O(n) time."""
        curr = self._head
        while curr is not None:
            if self._key_fn(curr.data) == student_id:
                return curr.data
            curr = curr.next
        return None

    def delete_by_student_id(self, student_id: Any) -> T:
        """Delete the first node matching student_id in O(n) time."""
        prev: SinglyLinkedNode[T] | None = None
        curr = self._head
        while curr is not None:
            if self._key_fn(curr.data) == student_id:
                if prev is None:
                    self._head = curr.next
                else:
                    prev.next = curr.next
                self._size -= 1
                return curr.data
            prev = curr
            curr = curr.next
        raise KeyNotFoundError(f"Student ID '{student_id}' not found in SinglyLinkedList.")

    def display_all(self) -> list[T]:
        """Traverse all nodes from head to tail in O(n) time."""
        items: list[T] = []
        curr = self._head
        while curr is not None:
            items.append(curr.data)
            curr = curr.next
        return items

    def reverse(self) -> None:
        """Reverse the linked list in-place in O(n) time and O(1) space."""
        prev: SinglyLinkedNode[T] | None = None
        curr = self._head
        while curr is not None:
            nxt = curr.next
            curr.next = prev
            prev = curr
            curr = nxt
        self._head = prev
