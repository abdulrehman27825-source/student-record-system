from collections.abc import Iterator
from typing import Generic, TypeVar

from dsa.types import InvalidIndexError

T = TypeVar("T")


class DynamicArray(Generic[T]):
    """Manually implemented dynamic array with automatic capacity doubling.

    Supports O(1) indexed access/update, amortized O(1) append, and O(n) insert/delete.
    """

    def __init__(self, initial_capacity: int = 8) -> None:
        if initial_capacity < 1:
            raise ValueError("initial_capacity must be at least 1.")
        self._capacity: int = initial_capacity
        self._size: int = 0
        self._data: list[T | None] = [None] * self._capacity

    def __len__(self) -> int:
        return self._size

    def capacity(self) -> int:
        return self._capacity

    def is_empty(self) -> bool:
        return self._size == 0

    def _resize(self, new_capacity: int) -> None:
        new_buffer: list[T | None] = [None] * new_capacity
        for idx in range(self._size):
            new_buffer[idx] = self._data[idx]
        self._data = new_buffer
        self._capacity = new_capacity

    def get(self, index: int) -> T:
        """Return element at index in O(1) time."""
        if index < 0 or index >= self._size:
            raise InvalidIndexError(f"Index {index} out of bounds for size {self._size}.")
        item = self._data[index]
        assert item is not None
        return item

    def set(self, index: int, value: T) -> None:
        """Update element at index in O(1) time."""
        if index < 0 or index >= self._size:
            raise InvalidIndexError(f"Index {index} out of bounds for size {self._size}.")
        self._data[index] = value

    def append(self, value: T) -> None:
        """Append element at the end in amortized O(1) time."""
        if self._size == self._capacity:
            self._resize(self._capacity * 2)
        self._data[self._size] = value
        self._size += 1

    def insert(self, index: int, value: T) -> None:
        """Insert element at index in O(n) time."""
        if index < 0 or index > self._size:
            raise InvalidIndexError(f"Insert index {index} out of bounds for size {self._size}.")
        if self._size == self._capacity:
            self._resize(self._capacity * 2)
        for i in range(self._size, index, -1):
            self._data[i] = self._data[i - 1]
        self._data[index] = value
        self._size += 1

    def delete(self, index: int) -> T:
        """Remove and return element at index in O(n) time."""
        if index < 0 or index >= self._size:
            raise InvalidIndexError(f"Delete index {index} out of bounds for size {self._size}.")
        removed = self._data[index]
        for i in range(index, self._size - 1):
            self._data[i] = self._data[i + 1]
        self._size -= 1
        self._data[self._size] = None
        if self._size > 0 and self._size <= self._capacity // 4 and self._capacity > 8:
            self._resize(max(8, self._capacity // 2))
        assert removed is not None
        return removed

    def traverse(self) -> list[T]:
        """Return a shallow Python list snapshot of all stored elements in O(n) time."""
        result: list[T] = []
        for i in range(self._size):
            item = self._data[i]
            if item is not None:
                result.append(item)
        return result

    def __iter__(self) -> Iterator[T]:
        for i in range(self._size):
            item = self._data[i]
            if item is not None:
                yield item
