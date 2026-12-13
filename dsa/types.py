from dataclasses import dataclass, field
from typing import Any, Generic, TypeVar

T = TypeVar("T")


class DSAError(Exception):
    """Base exception for custom data structure operations."""


class UnderflowError(DSAError):
    """Raised when popping, dequeuing, or peeking from an empty structure."""


class OverflowError(DSAError):
    """Raised when inserting into a fixed-capacity structure that is full."""


class DuplicateKeyError(DSAError):
    """Raised when inserting a duplicate unique key where prohibited."""


class KeyNotFoundError(DSAError):
    """Raised when deleting or looking up a missing key."""


class InvalidIndexError(DSAError):
    """Raised when an index is out of bounds."""


@dataclass
class AlgorithmMetrics:
    """Measured execution metrics returned by searching and sorting algorithms."""

    algorithm: str
    comparisons: int = 0
    swaps: int = 0
    steps: int = 0
    execution_time_ms: float = 0.0
    input_size: int = 0


@dataclass
class StepEvent:
    """Single trace frame for step-by-step DSA Lab visualizations."""

    step: int
    action: str
    indices: list[int] = field(default_factory=list)
    snapshot: list[Any] = field(default_factory=list)
    note: str = ""


@dataclass
class AlgorithmResult(Generic[T]):
    """Unified return container holding algorithm output, metrics, and optional trace."""

    data: T
    metrics: AlgorithmMetrics
    trace: list[StepEvent] = field(default_factory=list)
