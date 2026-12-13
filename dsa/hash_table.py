from dataclasses import dataclass
from typing import Any, Generic, Literal, TypeVar

from dsa.types import KeyNotFoundError

V = TypeVar("V")
CollisionStrategy = Literal["chaining", "open_addressing"]


@dataclass
class _HashEntry(Generic[V]):
    key: str
    value: V


_TOMBSTONE = object()


class HashTable(Generic[V]):
    """Manual Hash Table supporting separate chaining or open addressing (linear probing).

    Uses a custom polynomial rolling hash over UTF-8 code points and automatic resizing
    to keep average insert/search/delete at O(1) time.
    """

    def __init__(
        self,
        initial_capacity: int = 16,
        strategy: CollisionStrategy = "chaining",
        max_load_factor: float = 0.72,
    ) -> None:
        if initial_capacity < 4:
            raise ValueError("initial_capacity must be at least 4.")
        if strategy not in ("chaining", "open_addressing"):
            raise ValueError("strategy must be 'chaining' or 'open_addressing'.")
        self._capacity: int = initial_capacity
        self._strategy: CollisionStrategy = strategy
        self._max_load_factor: float = max_load_factor
        self._size: int = 0
        self._collisions: int = 0
        self._tombstones: int = 0

        if self._strategy == "chaining":
            self._buckets: list[list[_HashEntry[V]]] = [[] for _ in range(self._capacity)]
            self._slots: list[Any] = []
        else:
            self._buckets = []
            self._slots = [None] * self._capacity

    def __len__(self) -> int:
        return self._size

    @property
    def capacity(self) -> int:
        return self._capacity

    @property
    def collisions(self) -> int:
        return self._collisions

    @property
    def strategy(self) -> CollisionStrategy:
        return self._strategy

    def load_factor(self) -> float:
        return self._size / self._capacity

    @staticmethod
    def _custom_hash(key: str, capacity: int) -> int:
        """Deterministic polynomial rolling hash (base 131) modulo capacity."""
        if not isinstance(key, str) or key == "":
            raise ValueError("HashTable keys must be non-empty strings.")
        h = 0
        for ch in key:
            h = (h * 131 + ord(ch)) & 0x7FFFFFFF
        return h % capacity

    def _rehash(self, new_capacity: int) -> None:
        existing_items = self.items()
        self._capacity = new_capacity
        self._size = 0
        self._tombstones = 0
        if self._strategy == "chaining":
            self._buckets = [[] for _ in range(self._capacity)]
        else:
            self._slots = [None] * self._capacity
        for k, v in existing_items:
            self.insert(k, v)

    def insert(self, key: str, value: V) -> None:
        """Insert or update (key, value) in average O(1) time."""
        if self.strategy == "open_addressing" and (self._size + self._tombstones + 1) / self._capacity > self._max_load_factor:
            self._rehash(self._capacity * 2)
        elif self.strategy == "chaining" and (self._size + 1) / self._capacity > self._max_load_factor:
            self._rehash(self._capacity * 2)

        idx = self._custom_hash(key, self._capacity)
        if self._strategy == "chaining":
            bucket = self._buckets[idx]
            if len(bucket) > 0:
                # Collision only when another distinct key already occupies this bucket
                if all(entry.key != key for entry in bucket):
                    self._collisions += 1
            for entry in bucket:
                if entry.key == key:
                    entry.value = value
                    return
            bucket.append(_HashEntry(key=key, value=value))
            self._size += 1
            return

        # Open addressing (linear probing)
        first_tombstone: int | None = None
        for step in range(self._capacity):
            probe = (idx + step) % self._capacity
            slot = self._slots[probe]
            if slot is None:
                target = first_tombstone if first_tombstone is not None else probe
                if first_tombstone is not None:
                    self._tombstones -= 1
                self._slots[target] = _HashEntry(key=key, value=value)
                self._size += 1
                return
            if slot is _TOMBSTONE:
                if first_tombstone is None:
                    first_tombstone = probe
                continue
            if slot.key == key:
                slot.value = value
                return
            if step == 0:
                self._collisions += 1

    def search(self, key: str) -> tuple[V | None, int]:
        """Search for key; returns (value_or_none, probe_steps)."""
        idx = self._custom_hash(key, self._capacity)
        probes = 0
        if self._strategy == "chaining":
            bucket = self._buckets[idx]
            for entry in bucket:
                probes += 1
                if entry.key == key:
                    return entry.value, probes
            return None, max(1, probes)

        for step in range(self._capacity):
            probes += 1
            probe = (idx + step) % self._capacity
            slot = self._slots[probe]
            if slot is None:
                return None, probes
            if slot is _TOMBSTONE:
                continue
            if slot.key == key:
                return slot.value, probes
        return None, probes

    def get(self, key: str) -> V | None:
        val, _ = self.search(key)
        return val

    def delete(self, key: str) -> V:
        """Delete key and return its value; raises KeyNotFoundError if absent."""
        idx = self._custom_hash(key, self._capacity)
        if self._strategy == "chaining":
            bucket = self._buckets[idx]
            for i, entry in enumerate(bucket):
                if entry.key == key:
                    bucket.pop(i)
                    self._size -= 1
                    return entry.value
            raise KeyNotFoundError(f"Key '{key}' not found in HashTable.")

        for step in range(self._capacity):
            probe = (idx + step) % self._capacity
            slot = self._slots[probe]
            if slot is None:
                break
            if slot is _TOMBSTONE:
                continue
            if slot.key == key:
                removed = slot.value
                self._slots[probe] = _TOMBSTONE
                self._size -= 1
                self._tombstones += 1
                return removed
        raise KeyNotFoundError(f"Key '{key}' not found in HashTable.")

    def items(self) -> list[tuple[str, V]]:
        """Return all stored (key, value) pairs."""
        result: list[tuple[str, V]] = []
        if self._strategy == "chaining":
            for bucket in self._buckets:
                for entry in bucket:
                    result.append((entry.key, entry.value))
        else:
            for slot in self._slots:
                if slot is not None and slot is not _TOMBSTONE:
                    result.append((slot.key, slot.value))
        return result

    def bucket_snapshot(self) -> list[dict[str, Any]]:
        """Return structured bucket occupancy for DSA Lab visualization."""
        snapshot: list[dict[str, Any]] = []
        if self._strategy == "chaining":
            for idx, bucket in enumerate(self._buckets):
                snapshot.append(
                    {
                        "index": idx,
                        "keys": [e.key for e in bucket],
                    }
                )
        else:
            for idx, slot in enumerate(self._slots):
                if slot is None:
                    keys: list[str] = []
                elif slot is _TOMBSTONE:
                    keys = ["<TOMBSTONE>"]
                else:
                    keys = [slot.key]
                snapshot.append({"index": idx, "keys": keys})
        return snapshot
