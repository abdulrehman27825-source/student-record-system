import random

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.dependencies import get_scoped_department_ids
from backend.app.models.student import Student
from backend.app.models.user import User
from backend.app.schemas.dsa_lab import (
    BenchmarkEntryOut,
    BenchmarkResponse,
    DsaLabRunResponse,
    DsaLabStudentItem,
    DsaSearchLabRequest,
    DsaSortLabRequest,
    StepEventOut,
    StructureLabRequest,
    StructureLabResponse,
)
from backend.app.services.course_service import build_course_prerequisite_graph
from dsa.bst import AVLTree, BinarySearchTree
from dsa.circular_linked_list import CircularLinkedList
from dsa.doubly_linked_list import DoublyLinkedList
from dsa.hash_table import HashTable
from dsa.linked_list import SinglyLinkedList
from dsa.queue import CircularArrayQueue
from dsa.searching import (
    binary_search_iterative,
    binary_search_recursive,
    bst_search,
    hash_lookup,
    linear_search,
)
from dsa.sorting import make_student_key_fn, merge_sort, run_sort_algorithm
from dsa.stack import ArrayStack

COMPLEXITY_INFO: dict[str, dict[str, str]] = {
    "bubble": {"best": "O(n)", "average": "O(n^2)", "worst": "O(n^2)", "space": "O(1)"},
    "selection": {"best": "O(n^2)", "average": "O(n^2)", "worst": "O(n^2)", "space": "O(1)"},
    "insertion": {"best": "O(n)", "average": "O(n^2)", "worst": "O(n^2)", "space": "O(1)"},
    "merge": {"best": "O(n log n)", "average": "O(n log n)", "worst": "O(n log n)", "space": "O(n)"},
    "quick": {"best": "O(n log n)", "average": "O(n log n)", "worst": "O(n^2)", "space": "O(log n)"},
    "heap": {"best": "O(n log n)", "average": "O(n log n)", "worst": "O(n log n)", "space": "O(n)"},
    "linear": {"best": "O(1)", "average": "O(n)", "worst": "O(n)", "space": "O(1)"},
    "binary_iterative": {"best": "O(1)", "average": "O(log n)", "worst": "O(log n)", "space": "O(1)"},
    "binary_recursive": {"best": "O(1)", "average": "O(log n)", "worst": "O(log n)", "space": "O(log n)"},
    "hash": {"best": "O(1)", "average": "O(1)", "worst": "O(n)", "space": "O(n)"},
    "bst": {"best": "O(1)", "average": "O(log n)", "worst": "O(n)", "space": "O(n)"},
    "singly_linked_list": {"insert_head": "O(1)", "search": "O(n)", "delete": "O(n)", "space": "O(n)"},
    "doubly_linked_list": {"insert_ends": "O(1)", "delete_ends": "O(1)", "search": "O(n)", "space": "O(n)"},
    "circular_linked_list": {"append": "O(1)", "rotate": "O(1)", "traverse": "O(n)", "space": "O(n)"},
    "stack": {"push": "O(1)", "pop": "O(1)", "peek": "O(1)", "space": "O(n)"},
    "queue": {"enqueue": "O(1)", "dequeue": "O(1)", "front": "O(1)", "space": "O(n)"},
    "hash_table": {"insert": "O(1) avg", "search": "O(1) avg", "delete": "O(1) avg", "space": "O(n)"},
    "avl": {"insert": "O(log n)", "search": "O(log n)", "range": "O(k + log n)", "space": "O(n)"},
    "graph": {"bfs": "O(V + E)", "dfs": "O(V + E)", "topological_sort": "O(V + E)", "space": "O(V + E)"},
}


async def _load_real_student_dicts(
    db: AsyncSession,
    current_user: User,
    limit: int,
    *,
    expand_if_needed: bool = False,
) -> list[dict]:
    stmt = select(Student).where(Student.is_deleted.is_(False)).order_by(Student.student_code.asc())
    scoped = get_scoped_department_ids(current_user)
    if scoped is not None:
        if not scoped:
            return []
        stmt = stmt.where(Student.department_id.in_(scoped))
    students = list((await db.execute(stmt.limit(limit))).scalars().all())
    base = [
        {
            "student_code": s.student_code,
            "full_name": s.full_name,
            "cgpa": float(s.cgpa),
            "enrollment_date": s.enrollment_date.isoformat(),
            "department_code": s.department.code,
        }
        for s in students
    ]
    if not base or not expand_if_needed or len(base) >= limit:
        return base[:limit]

    # Sample synthetic variations derived from real DB records when testing larger benchmark N
    expanded: list[dict] = list(base)
    idx = 0
    while len(expanded) < limit:
        src = base[idx % len(base)]
        expanded.append(
            {
                **src,
                "student_code": f"{src['student_code']}-{idx}",
                "cgpa": round(max(1.5, min(4.0, src["cgpa"] + ((idx % 7) - 3) * 0.05)), 2),
            }
        )
        idx += 1
    return expanded


async def run_sorting_lab(
    db: AsyncSession, *, current_user: User, payload: DsaSortLabRequest
) -> DsaLabRunResponse:
    items = await _load_real_student_dicts(db, current_user, payload.dataset_size)
    # Shuffle deterministically so sorting steps are visually informative
    rng = random.Random(42)
    shuffled = list(items)
    rng.shuffle(shuffled)

    res = run_sort_algorithm(
        shuffled,
        algorithm=payload.algorithm,
        key_fn=make_student_key_fn(payload.sort_by),
        ascending=payload.ascending,
        record_trace=True,
    )
    return DsaLabRunResponse(
        algorithm=payload.algorithm,
        theoretical_complexity=COMPLEXITY_INFO[payload.algorithm],
        metrics=vars(res.metrics),
        initial_items=[DsaLabStudentItem(**x) for x in shuffled],
        result_items=[DsaLabStudentItem(**x) for x in res.data],
        trace=[
            StepEventOut(
                step=t.step,
                action=t.action,
                indices=t.indices,
                snapshot=t.snapshot,
                note=t.note,
            )
            for t in res.trace[:120]
        ],
    )


async def run_searching_lab(
    db: AsyncSession, *, current_user: User, payload: DsaSearchLabRequest
) -> DsaLabRunResponse:
    items = await _load_real_student_dicts(db, current_user, payload.dataset_size)
    key_fn = make_student_key_fn(payload.field)
    working_items = list(items)

    if payload.algorithm in ("binary_iterative", "binary_recursive"):
        working_items = merge_sort(items, key_fn=key_fn, ascending=True).data

    target_val: object = payload.target.strip()
    if payload.field == "cgpa":
        try:
            target_val = float(payload.target)
        except ValueError:
            target_val = -1.0

    if payload.algorithm == "linear":
        res = linear_search(working_items, target_val, key_fn=key_fn, record_trace=True)
        found_item = res.data
    elif payload.algorithm == "binary_iterative":
        res = binary_search_iterative(working_items, target_val, key_fn=key_fn, record_trace=True)
        found_item = res.data
    elif payload.algorithm == "binary_recursive":
        res = binary_search_recursive(working_items, target_val, key_fn=key_fn, record_trace=True)
        found_item = res.data
    elif payload.algorithm == "hash":
        res = hash_lookup(working_items, str(target_val), field=payload.field)
        found_item = res.data
    else:
        res_bst = bst_search(working_items, target_val, key_fn=key_fn)
        res = res_bst  # type: ignore[assignment]
        found_item = res_bst.data[0] if res_bst.data else None

    return DsaLabRunResponse(
        algorithm=payload.algorithm,
        theoretical_complexity=COMPLEXITY_INFO[payload.algorithm],
        metrics=vars(res.metrics),
        initial_items=[DsaLabStudentItem(**x) for x in working_items],
        result_items=[DsaLabStudentItem(**x) for x in working_items],
        found_item=DsaLabStudentItem(**found_item) if found_item else None,
        trace=[
            StepEventOut(
                step=t.step,
                action=t.action,
                indices=t.indices,
                snapshot=t.snapshot,
                note=t.note,
            )
            for t in res.trace
        ],
    )


async def run_benchmark_suite(
    db: AsyncSession,
    *,
    current_user: User,
    sort_by: str = "cgpa",
) -> BenchmarkResponse:
    sizes = [10, 25, 50, 100]
    algos: list[str] = ["bubble", "selection", "insertion", "merge", "quick", "heap"]
    entries: list[BenchmarkEntryOut] = []
    key_fn = make_student_key_fn(sort_by)

    for size in sizes:
        dataset = await _load_real_student_dicts(db, current_user, size, expand_if_needed=True)
        rng = random.Random(size)
        rng.shuffle(dataset)
        for algo in algos:
            res = run_sort_algorithm(
                dataset,
                algorithm=algo,  # type: ignore[arg-type]
                key_fn=key_fn,
                ascending=True,
                record_trace=False,
            )
            entries.append(
                BenchmarkEntryOut(
                    algorithm=algo,
                    input_size=len(dataset),
                    execution_time_ms=res.metrics.execution_time_ms,
                    comparisons=res.metrics.comparisons,
                    swaps=res.metrics.swaps,
                    big_o_average=COMPLEXITY_INFO[algo]["average"],
                )
            )
    return BenchmarkResponse(sort_by=sort_by, entries=entries)


async def run_structure_lab(
    db: AsyncSession, *, current_user: User, payload: StructureLabRequest
) -> StructureLabResponse:
    items = await _load_real_student_dicts(db, current_user, payload.dataset_size)
    struct = payload.structure
    complexity = COMPLEXITY_INFO[struct]

    if struct == "singly_linked_list":
        sll: SinglyLinkedList[dict] = SinglyLinkedList()
        for item in items:
            sll.insert_at_end(item)
        nodes = sll.display_all()
        sll.reverse()
        reversed_codes = [x["student_code"] for x in sll.display_all()]
        return StructureLabResponse(
            structure=struct,
            theoretical_complexity=complexity,
            summary={"node_count": sll.count_nodes(), "reversed_preview": reversed_codes[:6]},
            visualization=nodes,
        )

    if struct == "doubly_linked_list":
        dll: DoublyLinkedList[dict] = DoublyLinkedList()
        for item in items:
            dll.insert_back(item)
        return StructureLabResponse(
            structure=struct,
            theoretical_complexity=complexity,
            summary={"node_count": len(dll)},
            visualization={
                "forward": dll.traverse_forward(),
                "backward": dll.traverse_backward(),
            },
        )

    if struct == "circular_linked_list":
        cll: CircularLinkedList[str] = CircularLinkedList()
        sections = sorted({f"{x['department_code']}-Sec" for x in items}) or ["CS-A", "CS-B"]
        for sec in sections:
            cll.append(sec)
        return StructureLabResponse(
            structure=struct,
            theoretical_complexity=complexity,
            summary={"ring_size": len(cll), "turns_simulated": 8},
            visualization={
                "ring": cll.display_all(),
                "rotation_schedule": cll.round_robin_schedule(8),
            },
        )

    if struct == "stack":
        stack: ArrayStack[dict] = ArrayStack()
        for item in items:
            stack.push(item)
        peeked = stack.peek() if not stack.is_empty() else None
        return StructureLabResponse(
            structure=struct,
            theoretical_complexity=complexity,
            summary={"size": stack.size(), "top_element": peeked},
            visualization=list(reversed(stack.to_list())),
        )

    if struct == "queue":
        q: CircularArrayQueue[dict] = CircularArrayQueue()
        for item in items:
            q.enqueue(item)
        front_el = q.front() if not q.is_empty() else None
        return StructureLabResponse(
            structure=struct,
            theoretical_complexity=complexity,
            summary={"size": q.size(), "front_element": front_el},
            visualization=q.to_list(),
        )

    if struct == "hash_table":
        ht: HashTable[dict] = HashTable(
            initial_capacity=16,
            strategy=payload.hash_strategy,
        )
        for item in items:
            ht.insert(item["student_code"], item)
        return StructureLabResponse(
            structure=struct,
            theoretical_complexity=complexity,
            summary={
                "strategy": ht.strategy,
                "size": len(ht),
                "capacity": ht.capacity,
                "load_factor": round(ht.load_factor(), 3),
                "collisions": ht.collisions,
            },
            visualization=ht.bucket_snapshot(),
        )

    if struct in ("bst", "avl"):
        tree = AVLTree() if struct == "avl" else BinarySearchTree()
        for item in items:
            tree.insert(item["cgpa"], item)
        low, high = min(payload.range_low, payload.range_high), max(payload.range_low, payload.range_high)
        range_matches, visited = tree.range_query(low, high)
        return StructureLabResponse(
            structure=struct,
            theoretical_complexity=complexity,
            summary={
                "node_count": len(tree),
                "height": tree.height(),
                "range_low": low,
                "range_high": high,
                "range_match_count": len(range_matches),
                "nodes_visited": visited,
            },
            visualization={
                "tree": tree.to_tree_dict(),
                "inorder": tree.inorder(),
                "range_matches": range_matches,
            },
        )

    # Graph (course prerequisite DAG)
    graph, courses_by_id = await build_course_prerequisite_graph(db)
    has_cycle = graph.has_cycle()
    topo_ids = [] if has_cycle else graph.topological_sort()
    first_node = topo_ids[0] if topo_ids else (next(iter(courses_by_id.keys()), None))
    bfs_codes = [courses_by_id[cid].course_code for cid in graph.bfs(first_node)] if first_node else []
    dfs_codes = [courses_by_id[cid].course_code for cid in graph.dfs(first_node)] if first_node else []
    raw = graph.to_dict()

    return StructureLabResponse(
        structure=struct,
        theoretical_complexity=complexity,
        summary={
            "vertices": len(raw["nodes"]),
            "edges": len(raw["edges"]),
            "has_cycle": has_cycle,
            "topological_order": [courses_by_id[cid].course_code for cid in topo_ids if cid in courses_by_id],
            "bfs_from_root": bfs_codes,
            "dfs_from_root": dfs_codes,
        },
        visualization={
            "nodes": [
                {
                    "id": cid,
                    "course_code": courses_by_id[cid].course_code,
                    "title": courses_by_id[cid].title,
                    "semester": courses_by_id[cid].semester,
                }
                for cid in raw["nodes"]
                if cid in courses_by_id
            ],
            "edges": [
                {
                    "source": courses_by_id[e["source"]].course_code,
                    "target": courses_by_id[e["target"]].course_code,
                }
                for e in raw["edges"]
                if e["source"] in courses_by_id and e["target"] in courses_by_id
            ],
        },
    )
