import pytest

from dsa.hash_table import HashTable
from dsa.types import KeyNotFoundError


@pytest.mark.parametrize("strategy", ["chaining", "open_addressing"])
def test_hash_table_crud_resize_and_collisions(strategy: str) -> None:
    ht: HashTable[dict[str, str]] = HashTable(initial_capacity=4, strategy=strategy)  # type: ignore[arg-type]
    for i in range(20):
        code = f"STD-2026-{i:04d}"
        ht.insert(code, {"code": code, "idx": str(i)})

    assert len(ht) == 20
    assert ht.capacity >= 32
    assert ht.load_factor() <= 0.72

    # Update existing key
    ht.insert("STD-2026-0005", {"code": "STD-2026-0005", "idx": "updated"})
    assert len(ht) == 20
    val, probes = ht.search("STD-2026-0005")
    assert val == {"code": "STD-2026-0005", "idx": "updated"}
    assert probes >= 1

    # Missing key
    missing, _ = ht.search("STD-MISSING")
    assert missing is None

    # Delete and tombstone reuse
    deleted = ht.delete("STD-2026-0005")
    assert deleted["idx"] == "updated"
    assert ht.get("STD-2026-0005") is None
    assert len(ht) == 19

    with pytest.raises(KeyNotFoundError):
        ht.delete("STD-2026-0005")
    with pytest.raises(ValueError):
        ht.insert("", {"code": "empty"})
