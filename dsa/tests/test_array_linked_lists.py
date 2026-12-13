import pytest

from dsa.array_list import DynamicArray
from dsa.circular_linked_list import CircularLinkedList
from dsa.doubly_linked_list import DoublyLinkedList
from dsa.linked_list import SinglyLinkedList
from dsa.types import InvalidIndexError, KeyNotFoundError, UnderflowError


def test_dynamic_array_crud_and_resize() -> None:
    arr: DynamicArray[str] = DynamicArray(initial_capacity=2)
    assert arr.is_empty()
    arr.append("S1")
    arr.append("S2")
    arr.append("S3")  # triggers resize
    assert len(arr) == 3
    assert arr.capacity() >= 4
    arr.insert(1, "S1_5")
    assert arr.traverse() == ["S1", "S1_5", "S2", "S3"]
    arr.set(1, "S1_UPDATED")
    assert arr.get(1) == "S1_UPDATED"
    removed = arr.delete(1)
    assert removed == "S1_UPDATED"
    assert arr.traverse() == ["S1", "S2", "S3"]

    with pytest.raises(InvalidIndexError):
        arr.get(10)
    with pytest.raises(InvalidIndexError):
        arr.delete(-1)
    with pytest.raises(InvalidIndexError):
        arr.insert(99, "X")


def test_singly_linked_list_operations_and_edge_cases() -> None:
    sll: SinglyLinkedList[dict[str, str]] = SinglyLinkedList()
    assert sll.is_empty()
    assert sll.count_nodes() == 0
    assert sll.display_all() == []
    assert sll.search_by_student_id("STD-1") is None

    sll.insert_at_beginning({"student_code": "STD-2", "name": "B"})
    sll.insert_at_end({"student_code": "STD-3", "name": "C"})
    sll.insert_at_beginning({"student_code": "STD-1", "name": "A"})
    sll.insert_at_position(2, {"student_code": "STD-2B", "name": "B2"})
    assert sll.count_nodes() == 4
    assert [x["student_code"] for x in sll.display_all()] == ["STD-1", "STD-2", "STD-2B", "STD-3"]

    assert sll.search_by_student_id("STD-2B") == {"student_code": "STD-2B", "name": "B2"}
    deleted = sll.delete_by_student_id("STD-2B")
    assert deleted["student_code"] == "STD-2B"
    assert sll.count_nodes() == 3

    sll.reverse()
    assert [x["student_code"] for x in sll.display_all()] == ["STD-3", "STD-2", "STD-1"]

    with pytest.raises(KeyNotFoundError):
        sll.delete_by_student_id("STD-MISSING")
    with pytest.raises(InvalidIndexError):
        sll.insert_at_position(99, {"student_code": "X"})


def test_doubly_linked_list_forward_backward_and_delete() -> None:
    dll: DoublyLinkedList[dict[str, str]] = DoublyLinkedList()
    with pytest.raises(UnderflowError):
        dll.delete_front()
    with pytest.raises(UnderflowError):
        dll.delete_back()

    dll.insert_front({"student_code": "S2"})
    dll.insert_front({"student_code": "S1"})
    dll.insert_back({"student_code": "S3"})
    assert [x["student_code"] for x in dll.traverse_forward()] == ["S1", "S2", "S3"]
    assert [x["student_code"] for x in dll.traverse_backward()] == ["S3", "S2", "S1"]

    assert dll.delete_by_id("S2")["student_code"] == "S2"
    assert dll.delete_front()["student_code"] == "S1"
    assert dll.delete_back()["student_code"] == "S3"
    assert dll.is_empty()

    with pytest.raises(KeyNotFoundError):
        dll.delete_by_id("NONE")


def test_circular_linked_list_round_robin() -> None:
    cll: CircularLinkedList[str] = CircularLinkedList()
    assert cll.round_robin_schedule(3) == []
    with pytest.raises(UnderflowError):
        cll.rotate_next()

    cll.append("Section A")
    cll.append("Section B")
    cll.append("Section C")
    assert cll.display_all() == ["Section A", "Section B", "Section C"]
    assert cll.round_robin_schedule(5) == [
        "Section A",
        "Section B",
        "Section C",
        "Section A",
        "Section B",
    ]
