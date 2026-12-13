from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.permissions import Permission
from backend.app.database import get_db
from backend.app.dependencies import require_permission
from backend.app.models.user import User
from backend.app.schemas.dsa_lab import (
    BenchmarkResponse,
    DsaLabRunResponse,
    DsaSearchLabRequest,
    DsaSortLabRequest,
    StructureLabRequest,
    StructureLabResponse,
)
from backend.app.services.dsa_lab_service import (
    run_benchmark_suite,
    run_searching_lab,
    run_sorting_lab,
    run_structure_lab,
)

router = APIRouter(prefix="/dsa-lab", tags=["DSA Lab"])


@router.post("/sort", response_model=DsaLabRunResponse)
async def dsa_sort_lab(
    payload: DsaSortLabRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.DSA_LAB_ACCESS)),
) -> DsaLabRunResponse:
    return await run_sorting_lab(db, current_user=current_user, payload=payload)


@router.post("/search", response_model=DsaLabRunResponse)
async def dsa_search_lab(
    payload: DsaSearchLabRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.DSA_LAB_ACCESS)),
) -> DsaLabRunResponse:
    return await run_searching_lab(db, current_user=current_user, payload=payload)


@router.get("/benchmark", response_model=BenchmarkResponse)
async def dsa_benchmark(
    sort_by: str = Query("cgpa", pattern="^(full_name|student_code|cgpa|enrollment_date)$"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.DSA_LAB_ACCESS)),
) -> BenchmarkResponse:
    return await run_benchmark_suite(db, current_user=current_user, sort_by=sort_by)


@router.post("/structure", response_model=StructureLabResponse)
async def dsa_structure_lab(
    payload: StructureLabRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.DSA_LAB_ACCESS)),
) -> StructureLabResponse:
    return await run_structure_lab(db, current_user=current_user, payload=payload)
