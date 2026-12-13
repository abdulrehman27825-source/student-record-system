import pytest

from dsa.searching import (
    binary_search_iterative,
    binary_search_recursive,
    bst_search,
    hash_lookup,
    linear_search,
)
from dsa.sorting import (
    bubble_sort,
    heap_sort_records,
    insertion_sort,
    make_student_key_fn,
    merge_sort,
    quick_sort,
    selection_sort,
)

SAMPLE_STUDENTS = [
    {"student_code": "STD-03", "full_name": "Zara", "cgpa": 3.5, "enrollment_date": "2024-09-02"},
    {"student_code": "STD-01", "full_name": "Aarav", "cgpa": 3.9, "enrollment_date": "2024-09-01"},
    {"student_code": "STD-04", "full_name": "Bilal", "cgpa": 3.5, "enrollment_date": "2025-01-15"},
    {"student_code": "STD-02", "full_name": "Hira", "cgpa": 3.2, "enrollment_date": "2023-09-01"},
]


@pytest.mark.parametrize(
    "sort_fn",
    [bubble_sort, selection_sort, insertion_sort, merge_sort, quick_sort, heap_sort_records],
)
def test_all_sorting_algorithms_and_edge_cases(sort_fn) -> None:
    # Empty & single-element edge cases
    assert sort_fn([]).data == []
    assert sort_fn([SAMPLE_STUDENTS[0]]).data == [SAMPLE_STUDENTS[0]]

    # Sort by CGPA descending
    res_desc = sort_fn(
        SAMPLE_STUDENTS,
        key_fn=make_student_key_fn("cgpa"),
        ascending=False,
        record_trace=True,
    )
    assert [s["cgpa"] for s in res_desc.data] == [3.9, 3.5, 3.5, 3.2]
    assert res_desc.metrics.input_size == 4
    assert res_desc.metrics.comparisons >= 3

    # Sort by student_code ascending
    res_asc = sort_fn(
        SAMPLE_STUDENTS,
        key_fn=make_student_key_fn("student_code"),
        ascending=True,
    )
    assert [s["student_code"] for s in res_asc.data] == [
        "STD-01",
        "STD-02",
        "STD-03",
        "STD-04",
    ]


@pytest.mark.parametrize("stable_fn", [bubble_sort, insertion_sort, merge_sort])
def test_stable_sorts_preserve_tie_order(stable_fn) -> None:
    # STD-03 appears before STD-04, both have cgpa 3.5
    res = stable_fn(SAMPLE_STUDENTS, key_fn=make_student_key_fn("cgpa"), ascending=False)
    tied = [s["student_code"] for s in res.data if s["cgpa"] == 3.5]
    assert tied == ["STD-03", "STD-04"]


def test_searching_algorithms() -> None:
    key_fn = make_student_key_fn("student_code")
    sorted_students = merge_sort(SAMPLE_STUDENTS, key_fn=key_fn, ascending=True).data

    lin = linear_search(SAMPLE_STUDENTS, "std-02", key_fn=key_fn, record_trace=True)
    assert lin.data is not None and lin.data["full_name"] == "Hira"
    assert len(lin.trace) >= 1

    bin_it = binary_search_iterative(sorted_students, "STD-03", key_fn=key_fn, record_trace=True)
    assert bin_it.data is not None and bin_it.data["full_name"] == "Zara"

    bin_rec = binary_search_recursive(sorted_students, "STD-01", key_fn=key_fn, record_trace=True)
    assert bin_rec.data is not None and bin_rec.data["full_name"] == "Aarav"

    missing = binary_search_iterative(sorted_students, "STD-99", key_fn=key_fn)
    assert missing.data is None

    h_res = hash_lookup(SAMPLE_STUDENTS, "STD-04", field="student_code")
    assert h_res.data is not None and h_res.data["full_name"] == "Bilal"

    b_res = bst_search(SAMPLE_STUDENTS, 3.5, key_fn=lambda s: s["cgpa"])
    assert len(b_res.data) == 2
