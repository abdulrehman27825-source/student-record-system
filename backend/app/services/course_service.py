import uuid

from fastapi import status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.exceptions import AppException
from backend.app.models.course import Course, CoursePrerequisite
from backend.app.models.department import Department
from backend.app.schemas.course import (
    CourseCreate,
    CourseGraphResponse,
    CourseUpdate,
    GraphEdgeOut,
    GraphNodeOut,
)
from backend.app.services.audit_service import record_audit_log
from dsa.graph import AdjacencyListGraph


async def build_course_prerequisite_graph(
    db: AsyncSession,
    *,
    extra_edges: list[tuple[str, str]] | None = None,
    replace_course_id: str | None = None,
    replacement_prereqs: list[str] | None = None,
) -> tuple[AdjacencyListGraph, dict[str, Course]]:
    """Build manual AdjacencyListGraph from courses & prerequisites (prereq -> course)."""
    courses = list((await db.execute(select(Course).order_by(Course.semester, Course.course_code))).scalars().all())
    by_id: dict[str, Course] = {str(c.id): c for c in courses}

    graph = AdjacencyListGraph(directed=True)
    for c in courses:
        graph.add_vertex(str(c.id))

    edges = (await db.execute(select(CoursePrerequisite))).scalars().all()
    for edge in edges:
        cid = str(edge.course_id)
        pid = str(edge.prerequisite_course_id)
        if replace_course_id is not None and cid == replace_course_id:
            continue
        if cid in by_id and pid in by_id:
            graph.add_edge(pid, cid)

    if replace_course_id is not None and replacement_prereqs is not None:
        graph.add_vertex(replace_course_id)
        for pid in replacement_prereqs:
            graph.add_edge(pid, replace_course_id)

    if extra_edges:
        for u, v in extra_edges:
            graph.add_edge(u, v)

    return graph, by_id


async def list_courses(
    db: AsyncSession,
    *,
    page: int = 1,
    page_size: int = 20,
    department_id: uuid.UUID | None = None,
    semester: int | None = None,
    search: str | None = None,
) -> tuple[list[Course], int]:
    stmt = select(Course)
    count_stmt = select(func.count(Course.id))

    if department_id is not None:
        stmt = stmt.where(Course.department_id == department_id)
        count_stmt = count_stmt.where(Course.department_id == department_id)
    if semester is not None:
        stmt = stmt.where(Course.semester == semester)
        count_stmt = count_stmt.where(Course.semester == semester)
    if search:
        pattern = f"%{search.strip()}%"
        cond = Course.course_code.ilike(pattern) | Course.title.ilike(pattern)
        stmt = stmt.where(cond)
        count_stmt = count_stmt.where(cond)

    total = (await db.execute(count_stmt)).scalar_one()
    rows = (
        await db.execute(
            stmt.order_by(Course.semester.asc(), Course.course_code.asc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).scalars().all()
    return list(rows), int(total)


async def create_course(
    db: AsyncSession,
    *,
    payload: CourseCreate,
    actor_id: uuid.UUID,
    ip_address: str | None,
) -> Course:
    code = payload.course_code.strip().upper()
    existing = (await db.execute(select(Course).where(Course.course_code == code))).scalar_one_or_none()
    if existing is not None:
        raise AppException(
            status_code=status.HTTP_409_CONFLICT,
            code="COURSE_CODE_EXISTS",
            message=f"Course code '{code}' already exists.",
        )

    dept = (await db.execute(select(Department).where(Department.id == payload.department_id))).scalar_one_or_none()
    if dept is None:
        raise AppException(
            status_code=status.HTTP_404_NOT_FOUND,
            code="DEPARTMENT_NOT_FOUND",
            message="Department not found.",
        )

    prereqs: list[Course] = []
    if payload.prerequisite_ids:
        prereqs = list(
            (await db.execute(select(Course).where(Course.id.in_(payload.prerequisite_ids)))).scalars().all()
        )
        if len(prereqs) != len(set(payload.prerequisite_ids)):
            raise AppException(
                status_code=status.HTTP_400_BAD_REQUEST,
                code="INVALID_PREREQUISITES",
                message="One or more prerequisite course IDs do not exist.",
            )

    course = Course(
        course_code=code,
        title=payload.title.strip(),
        credit_hours=payload.credit_hours,
        department_id=payload.department_id,
        semester=payload.semester,
        description=payload.description.strip() if payload.description else None,
        is_active=payload.is_active,
        prerequisites=prereqs,
    )
    db.add(course)
    await db.flush()
    await record_audit_log(
        db,
        user_id=actor_id,
        action="CREATE",
        entity="course",
        entity_id=course.id,
        details={"course_code": course.course_code, "title": course.title},
        ip_address=ip_address,
    )
    await db.commit()
    await db.refresh(course)
    return course


async def update_course(
    db: AsyncSession,
    *,
    course_id: uuid.UUID,
    payload: CourseUpdate,
    actor_id: uuid.UUID,
    ip_address: str | None,
) -> Course:
    course = (await db.execute(select(Course).where(Course.id == course_id))).scalar_one_or_none()
    if course is None:
        raise AppException(
            status_code=status.HTTP_404_NOT_FOUND,
            code="COURSE_NOT_FOUND",
            message="Course not found.",
        )

    if payload.course_code is not None:
        new_code = payload.course_code.strip().upper()
        conflict = (
            await db.execute(
                select(Course).where(Course.course_code == new_code, Course.id != course_id)
            )
        ).scalar_one_or_none()
        if conflict is not None:
            raise AppException(
                status_code=status.HTTP_409_CONFLICT,
                code="COURSE_CODE_EXISTS",
                message=f"Course code '{new_code}' already exists.",
            )
        course.course_code = new_code

    if payload.title is not None:
        course.title = payload.title.strip()
    if payload.credit_hours is not None:
        course.credit_hours = payload.credit_hours
    if payload.department_id is not None:
        dept = (
            await db.execute(select(Department).where(Department.id == payload.department_id))
        ).scalar_one_or_none()
        if dept is None:
            raise AppException(
                status_code=status.HTTP_404_NOT_FOUND,
                code="DEPARTMENT_NOT_FOUND",
                message="Department not found.",
            )
        course.department_id = payload.department_id
    if payload.semester is not None:
        course.semester = payload.semester
    if payload.description is not None:
        course.description = payload.description.strip()
    if payload.is_active is not None:
        course.is_active = payload.is_active

    if payload.prerequisite_ids is not None:
        if course_id in payload.prerequisite_ids:
            raise AppException(
                status_code=status.HTTP_400_BAD_REQUEST,
                code="SELF_PREREQUISITE",
                message="A course cannot be a prerequisite of itself.",
            )
        prereqs = list(
            (await db.execute(select(Course).where(Course.id.in_(payload.prerequisite_ids)))).scalars().all()
        )
        if len(prereqs) != len(set(payload.prerequisite_ids)):
            raise AppException(
                status_code=status.HTTP_400_BAD_REQUEST,
                code="INVALID_PREREQUISITES",
                message="One or more prerequisite course IDs do not exist.",
            )
        # Validate DAG acyclicity with manual Graph.has_cycle()
        graph, _ = await build_course_prerequisite_graph(
            db,
            replace_course_id=str(course_id),
            replacement_prereqs=[str(pid) for pid in payload.prerequisite_ids],
        )
        if graph.has_cycle():
            raise AppException(
                status_code=status.HTTP_400_BAD_REQUEST,
                code="PREREQUISITE_CYCLE_DETECTED",
                message="Prerequisite update rejected because it introduces a dependency cycle.",
            )
        course.prerequisites = prereqs

    await record_audit_log(
        db,
        user_id=actor_id,
        action="UPDATE",
        entity="course",
        entity_id=course.id,
        details=payload.model_dump(exclude_none=True, mode="json"),
        ip_address=ip_address,
    )
    await db.commit()
    await db.refresh(course)
    return course


async def get_course_graph_analysis(db: AsyncSession) -> CourseGraphResponse:
    """Use AdjacencyListGraph to compute prerequisite DAG topological order and cycle state."""
    graph, by_id = await build_course_prerequisite_graph(db)
    has_cycle = graph.has_cycle()
    topo_ids = [] if has_cycle else graph.topological_sort()
    topo_codes = [by_id[cid].course_code for cid in topo_ids if cid in by_id]

    raw = graph.to_dict()
    nodes = [
        GraphNodeOut(
            id=cid,
            course_code=by_id[cid].course_code,
            title=by_id[cid].title,
            semester=by_id[cid].semester,
        )
        for cid in raw["nodes"]
        if cid in by_id
    ]
    edges = [
        GraphEdgeOut(
            source=by_id[e["source"]].course_code if e["source"] in by_id else e["source"],
            target=by_id[e["target"]].course_code if e["target"] in by_id else e["target"],
        )
        for e in raw["edges"]
    ]
    return CourseGraphResponse(
        nodes=nodes,
        edges=edges,
        topological_order=topo_codes,
        has_cycle=has_cycle,
    )
