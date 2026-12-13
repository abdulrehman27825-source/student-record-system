import pytest

from dsa.queue import CircularArrayQueue, LinkedQueue
from dsa.stack import ArrayStack, LinkedStack
from dsa.types import OverflowError, UnderflowError


def test_array_and_linked_stack() -> None:
    for stack in (ArrayStack[str](max_capacity=2), LinkedStack[str]()):
        assert stack.is_empty()
        with pytest.raises(UnderflowError):
            stack.pop()
        with pytest.raises(UnderflowError):
            stack.peek()

        stack.push("edit-1")
        stack.push("edit-2")
        assert stack.size() == 2
        assert stack.peek() == "edit-2"
        if isinstance(stack, ArrayStack):
            with pytest.raises(OverflowError):
                stack.push("edit-3")
        assert stack.pop() == "edit-2"
        assert stack.pop() == "edit-1"
        assert stack.is_empty()


def test_circular_and_linked_queue() -> None:
    for q in (CircularArrayQueue[int](initial_capacity=2), LinkedQueue[int]()):
        assert q.is_empty()
        with pytest.raises(UnderflowError):
            q.dequeue()
        with pytest.raises(UnderflowError):
            q.front()

        q.enqueue(10)
        q.enqueue(20)
        assert q.dequeue() == 10
        q.enqueue(30)
        q.enqueue(40)  # wraps/resizes in CircularArrayQueue
        assert q.front() == 20
        assert q.to_list() == [20, 30, 40]
        assert q.dequeue() == 20
        assert q.dequeue() == 30
        assert q.dequeue() == 40
        assert q.is_empty()

    fixed_q: CircularArrayQueue[int] = CircularArrayQueue(initial_capacity=2, fixed_capacity=True)
    fixed_q.enqueue(1)
    fixed_q.enqueue(2)
    with pytest.raises(OverflowError):
        fixed_q.enqueue(3)
