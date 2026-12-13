import time
from typing import Any, Callable, TypeVar

from dsa.bst import BinarySearchTree
from dsa.hash_table import HashTable
from dsa.types import AlgorithmMetrics, AlgorithmResult, StepEvent

T = TypeVar("T")


def _extract_attr(item: Any, field: str) -> Any:
    if isinstance(item, dict):
        return item.get(field)
    return getattr(item, field)


def _normalize_value(val: Any) -> Any:
    return val.lower() if isinstance(val, str) else val


def linear_search(
    records: list[T],
    target: Any,
    key_fn: Callable[[T], Any] | None = None,
    *,
    case_insensitive: bool = True,
    record_trace: bool = False,
) -> AlgorithmResult[T | None]:
    """Sequential linear search in O(n) time."""
    start = time.perf_counter()
    getter = key_fn or (lambda x: x)
    norm_target = _normalize_value(target) if case_insensitive else target
    metrics = AlgorithmMetrics(algorithm="linear_search", input_size=len(records))
    trace: list[StepEvent] = []

    for idx, item in enumerate(records):
        val = getter(item)
        norm_val = _normalize_value(val) if case_insensitive else val
        metrics.comparisons += 1
        metrics.steps += 1
        if record_trace:
            trace.append(
                StepEvent(
                    step=metrics.steps,
                    action="compare",
                    indices=[idx],
                    note=f"Check index {idx}: {val}",
                )
            )
        if norm_val == norm_target:
            if record_trace:
                trace.append(
                    StepEvent(
                        step=metrics.steps + 1,
                        action="found",
                        indices=[idx],
                        note=f"Matched target at index {idx}",
                    )
                )
            metrics.execution_time_ms = round((time.perf_counter() - start) * 1000, 4)
            return AlgorithmResult(data=item, metrics=metrics, trace=trace)

    metrics.execution_time_ms = round((time.perf_counter() - start) * 1000, 4)
    return AlgorithmResult(data=None, metrics=metrics, trace=trace)


def binary_search_iterative(
    sorted_records: list[T],
    target: Any,
    key_fn: Callable[[T], Any] | None = None,
    *,
    case_insensitive: bool = True,
    record_trace: bool = False,
) -> AlgorithmResult[T | None]:
    """Iterative binary search on ascending sorted records in O(log n) time."""
    start = time.perf_counter()
    getter = key_fn or (lambda x: x)
    norm_target = _normalize_value(target) if case_insensitive else target
    metrics = AlgorithmMetrics(algorithm="binary_search_iterative", input_size=len(sorted_records))
    trace: list[StepEvent] = []

    low = 0
    high = len(sorted_records) - 1

    while low <= high:
        mid = low + (high - low) // 2
        val = getter(sorted_records[mid])
        norm_val = _normalize_value(val) if case_insensitive else val
        metrics.comparisons += 1
        metrics.steps += 1

        if record_trace:
            trace.append(
                StepEvent(
                    step=metrics.steps,
                    action="probe",
                    indices=[low, mid, high],
                    note=f"low={low}, mid={mid}, high={high} -> {val}",
                )
            )

        if norm_val == norm_target:
            if record_trace:
                trace.append(
                    StepEvent(
                        step=metrics.steps + 1,
                        action="found",
                        indices=[mid],
                        note=f"Matched target at index {mid}",
                    )
                )
            metrics.execution_time_ms = round((time.perf_counter() - start) * 1000, 4)
            return AlgorithmResult(data=sorted_records[mid], metrics=metrics, trace=trace)

        metrics.comparisons += 1
        if norm_val < norm_target:
            low = mid + 1
        else:
            high = mid - 1

    metrics.execution_time_ms = round((time.perf_counter() - start) * 1000, 4)
    return AlgorithmResult(data=None, metrics=metrics, trace=trace)


def binary_search_recursive(
    sorted_records: list[T],
    target: Any,
    key_fn: Callable[[T], Any] | None = None,
    *,
    case_insensitive: bool = True,
    record_trace: bool = False,
) -> AlgorithmResult[T | None]:
    """Recursive binary search on ascending sorted records in O(log n) time."""
    start = time.perf_counter()
    getter = key_fn or (lambda x: x)
    norm_target = _normalize_value(target) if case_insensitive else target
    metrics = AlgorithmMetrics(algorithm="binary_search_recursive", input_size=len(sorted_records))
    trace: list[StepEvent] = []

    def _recurse(low: int, high: int) -> T | None:
        if low > high:
            return None
        mid = low + (high - low) // 2
        val = getter(sorted_records[mid])
        norm_val = _normalize_value(val) if case_insensitive else val
        metrics.comparisons += 1
        metrics.steps += 1

        if record_trace:
            trace.append(
                StepEvent(
                    step=metrics.steps,
                    action="probe",
                    indices=[low, mid, high],
                    note=f"low={low}, mid={mid}, high={high} -> {val}",
                )
            )

        if norm_val == norm_target:
            if record_trace:
                trace.append(
                    StepEvent(
                        step=metrics.steps + 1,
                        action="found",
                        indices=[mid],
                        note=f"Matched target at index {mid}",
                    )
                )
            return sorted_records[mid]

        metrics.comparisons += 1
        if norm_val < norm_target:
            return _recurse(mid + 1, high)
        return _recurse(low, mid - 1)

    found = _recurse(0, len(sorted_records) - 1)
    metrics.execution_time_ms = round((time.perf_counter() - start) * 1000, 4)
    return AlgorithmResult(data=found, metrics=metrics, trace=trace)


def hash_lookup(
    records: list[T],
    target_key: str,
    field: str = "student_code",
    *,
    strategy: str = "chaining",
) -> AlgorithmResult[T | None]:
    """Build a manual HashTable and perform O(1) average lookup."""
    table: HashTable[T] = HashTable(
        initial_capacity=max(16, len(records) * 2),
        strategy="open_addressing" if strategy == "open_addressing" else "chaining",
    )
    for item in records:
        key_val = str(_extract_attr(item, field))
        table.insert(key_val, item)

    start = time.perf_counter()
    found, probes = table.search(target_key)
    elapsed_ms = round((time.perf_counter() - start) * 1000, 4)

    metrics = AlgorithmMetrics(
        algorithm=f"hash_lookup_{table.strategy}",
        comparisons=probes,
        steps=probes,
        execution_time_ms=elapsed_ms,
        input_size=len(records),
    )
    return AlgorithmResult(data=found, metrics=metrics)


def bst_search(
    records: list[T],
    target_key: Any,
    key_fn: Callable[[T], Any] | None = None,
) -> AlgorithmResult[list[T]]:
    """Build a manual BinarySearchTree and search for all records matching `target_key`."""
    getter = key_fn or (lambda x: x)
    tree: BinarySearchTree[T] = BinarySearchTree()
    for item in records:
        tree.insert(getter(item), item)

    start = time.perf_counter()
    found, comparisons = tree.search(target_key)
    elapsed_ms = round((time.perf_counter() - start) * 1000, 4)

    metrics = AlgorithmMetrics(
        algorithm="bst_search",
        comparisons=comparisons,
        steps=comparisons,
        execution_time_ms=elapsed_ms,
        input_size=len(records),
    )
    return AlgorithmResult(data=found, metrics=metrics)
