import time
from typing import Any, Callable, Literal, TypeVar

from dsa.heap import MaxHeap, MinHeap
from dsa.types import AlgorithmMetrics, AlgorithmResult, StepEvent

T = TypeVar("T")
SortAlgorithmName = Literal[
    "bubble",
    "selection",
    "insertion",
    "merge",
    "quick",
    "heap",
]


def make_student_key_fn(sort_by: str) -> Callable[[Any], Any]:
    """Create a normalized key extractor for student records (dicts or ORM/DTO objects)."""

    def _get(record: Any, attr: str) -> Any:
        if isinstance(record, dict):
            return record.get(attr)
        return getattr(record, attr)

    def _extractor(record: Any) -> Any:
        val = _get(record, sort_by)
        if sort_by in ("full_name", "student_code", "registration_number"):
            return str(val or "").lower()
        if sort_by == "cgpa":
            return float(val or 0.0)
        if sort_by == "enrollment_date":
            return str(val or "")
        return val

    return _extractor


def _should_swap(left_key: Any, right_key: Any, ascending: bool) -> bool:
    return left_key > right_key if ascending else left_key < right_key


def _snapshot_values(arr: list[T], key_fn: Callable[[T], Any], max_items: int = 40) -> list[Any]:
    return [key_fn(item) for item in arr[:max_items]]


def bubble_sort(
    records: list[T],
    key_fn: Callable[[T], Any] | None = None,
    *,
    ascending: bool = True,
    record_trace: bool = False,
) -> AlgorithmResult[list[T]]:
    """Stable Bubble Sort with early-exit optimization. Best O(n), Avg/Worst O(n^2)."""
    start = time.perf_counter()
    getter = key_fn or (lambda x: x)
    arr = list(records)
    n = len(arr)
    metrics = AlgorithmMetrics(algorithm="bubble_sort", input_size=n)
    trace: list[StepEvent] = []

    for i in range(n):
        swapped = False
        for j in range(0, n - i - 1):
            metrics.comparisons += 1
            metrics.steps += 1
            if _should_swap(getter(arr[j]), getter(arr[j + 1]), ascending):
                arr[j], arr[j + 1] = arr[j + 1], arr[j]
                metrics.swaps += 1
                swapped = True
                if record_trace:
                    trace.append(
                        StepEvent(
                            step=metrics.steps,
                            action="swap",
                            indices=[j, j + 1],
                            snapshot=_snapshot_values(arr, getter),
                            note=f"Swapped indices {j} and {j + 1}",
                        )
                    )
        if not swapped:
            break

    metrics.execution_time_ms = round((time.perf_counter() - start) * 1000, 4)
    return AlgorithmResult(data=arr, metrics=metrics, trace=trace)


def selection_sort(
    records: list[T],
    key_fn: Callable[[T], Any] | None = None,
    *,
    ascending: bool = True,
    record_trace: bool = False,
) -> AlgorithmResult[list[T]]:
    """Selection Sort. Best/Avg/Worst O(n^2) comparisons, O(n) swaps."""
    start = time.perf_counter()
    getter = key_fn or (lambda x: x)
    arr = list(records)
    n = len(arr)
    metrics = AlgorithmMetrics(algorithm="selection_sort", input_size=n)
    trace: list[StepEvent] = []

    for i in range(n):
        selected = i
        for j in range(i + 1, n):
            metrics.comparisons += 1
            metrics.steps += 1
            if _should_swap(getter(arr[selected]), getter(arr[j]), ascending):
                selected = j
        if selected != i:
            arr[i], arr[selected] = arr[selected], arr[i]
            metrics.swaps += 1
            if record_trace:
                trace.append(
                    StepEvent(
                        step=metrics.steps,
                        action="swap",
                        indices=[i, selected],
                        snapshot=_snapshot_values(arr, getter),
                        note=f"Placed element at index {i}",
                    )
                )

    metrics.execution_time_ms = round((time.perf_counter() - start) * 1000, 4)
    return AlgorithmResult(data=arr, metrics=metrics, trace=trace)


def insertion_sort(
    records: list[T],
    key_fn: Callable[[T], Any] | None = None,
    *,
    ascending: bool = True,
    record_trace: bool = False,
) -> AlgorithmResult[list[T]]:
    """Stable Insertion Sort. Best O(n), Avg/Worst O(n^2)."""
    start = time.perf_counter()
    getter = key_fn or (lambda x: x)
    arr = list(records)
    n = len(arr)
    metrics = AlgorithmMetrics(algorithm="insertion_sort", input_size=n)
    trace: list[StepEvent] = []

    for i in range(1, n):
        current = arr[i]
        curr_key = getter(current)
        j = i - 1
        while j >= 0:
            metrics.comparisons += 1
            metrics.steps += 1
            if _should_swap(getter(arr[j]), curr_key, ascending):
                arr[j + 1] = arr[j]
                metrics.swaps += 1
                j -= 1
            else:
                break
        arr[j + 1] = current
        if record_trace:
            trace.append(
                StepEvent(
                    step=metrics.steps,
                    action="insert",
                    indices=[j + 1, i],
                    snapshot=_snapshot_values(arr, getter),
                    note=f"Inserted element into index {j + 1}",
                )
            )

    metrics.execution_time_ms = round((time.perf_counter() - start) * 1000, 4)
    return AlgorithmResult(data=arr, metrics=metrics, trace=trace)


def merge_sort(
    records: list[T],
    key_fn: Callable[[T], Any] | None = None,
    *,
    ascending: bool = True,
    record_trace: bool = False,
) -> AlgorithmResult[list[T]]:
    """Stable Merge Sort. Guaranteed O(n log n) worst-case time, O(n) space."""
    start = time.perf_counter()
    getter = key_fn or (lambda x: x)
    arr = list(records)
    n = len(arr)
    metrics = AlgorithmMetrics(algorithm="merge_sort", input_size=n)
    trace: list[StepEvent] = []

    def _merge(left: list[T], right: list[T], offset: int) -> list[T]:
        merged: list[T] = []
        i = 0
        j = 0
        while i < len(left) and j < len(right):
            metrics.comparisons += 1
            metrics.steps += 1
            kl = getter(left[i])
            kr = getter(right[j])
            take_left = (kl <= kr) if ascending else (kl >= kr)
            if take_left:
                merged.append(left[i])
                i += 1
            else:
                merged.append(right[j])
                j += 1
                metrics.swaps += 1
        while i < len(left):
            merged.append(left[i])
            i += 1
            metrics.steps += 1
        while j < len(right):
            merged.append(right[j])
            j += 1
            metrics.steps += 1

        if record_trace:
            for k, val in enumerate(merged):
                arr[offset + k] = val
            trace.append(
                StepEvent(
                    step=metrics.steps,
                    action="merge",
                    indices=[offset, offset + len(merged) - 1],
                    snapshot=_snapshot_values(arr, getter),
                    note=f"Merged range [{offset}..{offset + len(merged) - 1}]",
                )
            )
        return merged

    def _sort(slice_list: list[T], offset: int) -> list[T]:
        if len(slice_list) <= 1:
            return slice_list
        mid = len(slice_list) // 2
        left = _sort(slice_list[:mid], offset)
        right = _sort(slice_list[mid:], offset + mid)
        return _merge(left, right, offset)

    sorted_data = _sort(arr, 0)
    metrics.execution_time_ms = round((time.perf_counter() - start) * 1000, 4)
    return AlgorithmResult(data=sorted_data, metrics=metrics, trace=trace)


def quick_sort(
    records: list[T],
    key_fn: Callable[[T], Any] | None = None,
    *,
    ascending: bool = True,
    record_trace: bool = False,
) -> AlgorithmResult[list[T]]:
    """In-place Quick Sort using median-of-three pivot selection. Avg O(n log n), Worst O(n^2)."""
    start = time.perf_counter()
    getter = key_fn or (lambda x: x)
    arr = list(records)
    n = len(arr)
    metrics = AlgorithmMetrics(algorithm="quick_sort", input_size=n)
    trace: list[StepEvent] = []

    def _median_of_three(low: int, high: int) -> int:
        mid = low + (high - low) // 2
        kl, km, kh = getter(arr[low]), getter(arr[mid]), getter(arr[high])
        if (kl <= km <= kh) or (kh <= km <= kl):
            return mid
        if (km <= kl <= kh) or (kh <= kl <= km):
            return low
        return high

    def _partition(low: int, high: int) -> int:
        pivot_idx = _median_of_three(low, high)
        arr[pivot_idx], arr[high] = arr[high], arr[pivot_idx]
        if pivot_idx != high:
            metrics.swaps += 1
        pivot_key = getter(arr[high])
        i = low - 1
        for j in range(low, high):
            metrics.comparisons += 1
            metrics.steps += 1
            curr_key = getter(arr[j])
            in_left = (curr_key <= pivot_key) if ascending else (curr_key >= pivot_key)
            if in_left:
                i += 1
                if i != j:
                    arr[i], arr[j] = arr[j], arr[i]
                    metrics.swaps += 1
        arr[i + 1], arr[high] = arr[high], arr[i + 1]
        if i + 1 != high:
            metrics.swaps += 1
        if record_trace:
            trace.append(
                StepEvent(
                    step=metrics.steps,
                    action="partition",
                    indices=[i + 1],
                    snapshot=_snapshot_values(arr, getter),
                    note=f"Pivot placed at index {i + 1}",
                )
            )
        return i + 1

    # Explicit iterative stack avoids Python recursion depth issues on sorted inputs
    stack: list[tuple[int, int]] = []
    if n > 1:
        stack.append((0, n - 1))
    while stack:
        low, high = stack.pop()
        if low < high:
            p = _partition(low, high)
            stack.append((low, p - 1))
            stack.append((p + 1, high))

    metrics.execution_time_ms = round((time.perf_counter() - start) * 1000, 4)
    return AlgorithmResult(data=arr, metrics=metrics, trace=trace)


def heap_sort_records(
    records: list[T],
    key_fn: Callable[[T], Any] | None = None,
    *,
    ascending: bool = True,
    record_trace: bool = False,
) -> AlgorithmResult[list[T]]:
    """Heap Sort using manual MinHeap (ascending) or MaxHeap (descending). O(n log n)."""
    start = time.perf_counter()
    getter = key_fn or (lambda x: x)
    n = len(records)
    metrics = AlgorithmMetrics(algorithm="heap_sort", input_size=n)
    trace: list[StepEvent] = []

    heap = MinHeap(key_fn=getter) if ascending else MaxHeap(key_fn=getter)
    heap.heapify(records)

    sorted_data: list[T] = []
    while not heap.is_empty():
        extracted = heap.extract()
        sorted_data.append(extracted)
        metrics.steps += 1
        if record_trace:
            trace.append(
                StepEvent(
                    step=metrics.steps,
                    action="extract",
                    indices=[len(sorted_data) - 1],
                    snapshot=_snapshot_values(sorted_data, getter),
                    note=f"Extracted element {len(sorted_data)}/{n}",
                )
            )

    metrics.comparisons = heap.comparisons
    metrics.swaps = heap.swaps
    metrics.execution_time_ms = round((time.perf_counter() - start) * 1000, 4)
    return AlgorithmResult(data=sorted_data, metrics=metrics, trace=trace)


def run_sort_algorithm(
    records: list[T],
    algorithm: SortAlgorithmName,
    key_fn: Callable[[T], Any] | None = None,
    *,
    ascending: bool = True,
    record_trace: bool = False,
) -> AlgorithmResult[list[T]]:
    """Dispatch sorting by algorithm name."""
    dispatch = {
        "bubble": bubble_sort,
        "selection": selection_sort,
        "insertion": insertion_sort,
        "merge": merge_sort,
        "quick": quick_sort,
        "heap": heap_sort_records,
    }
    fn = dispatch.get(algorithm)
    if fn is None:
        raise ValueError(f"Unsupported sorting algorithm: {algorithm}")
    return fn(records, key_fn=key_fn, ascending=ascending, record_trace=record_trace)
