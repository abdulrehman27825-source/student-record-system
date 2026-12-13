from typing import Any, Literal

from pydantic import BaseModel, Field


class DsaSortLabRequest(BaseModel):
    algorithm: Literal["bubble", "selection", "insertion", "merge", "quick", "heap"] = "merge"
    sort_by: Literal["full_name", "student_code", "cgpa", "enrollment_date"] = "cgpa"
    ascending: bool = False
    dataset_size: int = Field(20, ge=2, le=50)


class DsaSearchLabRequest(BaseModel):
    algorithm: Literal["linear", "binary_iterative", "binary_recursive", "hash", "bst"] = "binary_iterative"
    field: Literal["student_code", "full_name", "cgpa"] = "student_code"
    target: str = Field(..., min_length=1, max_length=120)
    dataset_size: int = Field(20, ge=2, le=100)


class StepEventOut(BaseModel):
    step: int
    action: str
    indices: list[int]
    snapshot: list[Any]
    note: str


class DsaLabStudentItem(BaseModel):
    student_code: str
    full_name: str
    cgpa: float
    enrollment_date: str
    department_code: str


class DsaLabRunResponse(BaseModel):
    algorithm: str
    theoretical_complexity: dict[str, str]
    metrics: dict[str, Any]
    initial_items: list[DsaLabStudentItem]
    result_items: list[DsaLabStudentItem]
    found_item: DsaLabStudentItem | None = None
    trace: list[StepEventOut]


class BenchmarkEntryOut(BaseModel):
    algorithm: str
    input_size: int
    execution_time_ms: float
    comparisons: int
    swaps: int
    big_o_average: str


class BenchmarkResponse(BaseModel):
    sort_by: str
    entries: list[BenchmarkEntryOut]


class StructureLabRequest(BaseModel):
    structure: Literal[
        "singly_linked_list",
        "doubly_linked_list",
        "circular_linked_list",
        "stack",
        "queue",
        "hash_table",
        "bst",
        "avl",
        "graph",
    ]
    dataset_size: int = Field(12, ge=3, le=30)
    hash_strategy: Literal["chaining", "open_addressing"] = "chaining"
    range_low: float = Field(3.0, ge=0.0, le=4.0)
    range_high: float = Field(4.0, ge=0.0, le=4.0)


class StructureLabResponse(BaseModel):
    structure: str
    theoretical_complexity: dict[str, str]
    summary: dict[str, Any]
    visualization: Any
