import math

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.permissions import Permission
from backend.app.database import get_db
from backend.app.dependencies import require_permission
from backend.app.models.user import User
from backend.app.schemas.audit import AuditLogOut
from backend.app.schemas.common import PaginatedResponse
from backend.app.services.audit_service import list_audit_logs

router = APIRouter(prefix="/audit-logs", tags=["Audit Logs"])


@router.get("", response_model=PaginatedResponse[AuditLogOut])
async def get_audit_logs(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    action: str | None = Query(None),
    entity: str | None = Query(None),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission(Permission.AUDIT_LOGS_READ)),
) -> PaginatedResponse[AuditLogOut]:
    rows, total = await list_audit_logs(
        db, page=page, page_size=page_size, action=action, entity=entity
    )
    items = [
        AuditLogOut(
            id=row.id,
            user_id=row.user_id,
            user_email=row.user.email if row.user else None,
            user_name=row.user.full_name if row.user else None,
            action=row.action,
            entity=row.entity,
            entity_id=row.entity_id,
            details=row.details,
            ip_address=row.ip_address,
            created_at=row.created_at,
        )
        for row in rows
    ]
    return PaginatedResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=math.ceil(total / page_size) if total else 0,
    )
