import uuid

from fastapi import UploadFile, status
import httpx

from backend.app.config import get_settings
from backend.app.exceptions import AppException

MAX_IMAGE_BYTES = 2 * 1024 * 1024  # 2 MB
ALLOWED_CONTENT_TYPES = {
    "image/jpeg": "jpg",
    "image/png": "png",
    "image/webp": "webp",
}


def _has_valid_image_signature(content_type: str, data: bytes) -> bool:
    if content_type == "image/jpeg":
        return len(data) >= 3 and data[:3] == b"\xff\xd8\xff"
    if content_type == "image/png":
        return len(data) >= 8 and data[:8] == b"\x89PNG\r\n\x1a\n"
    if content_type == "image/webp":
        return len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP"
    return False


async def upload_student_avatar(student_id: uuid.UUID, file: UploadFile) -> str:
    """Validate (JPEG/PNG/WebP, <= 2MB) and upload student avatar to Supabase Storage."""
    content_type = (file.content_type or "").lower()
    if content_type not in ALLOWED_CONTENT_TYPES:
        raise AppException(
            status_code=status.HTTP_400_BAD_REQUEST,
            code="INVALID_IMAGE_TYPE",
            message="Profile image must be JPEG, PNG, or WebP.",
        )

    payload = await file.read()
    if not payload:
        raise AppException(
            status_code=status.HTTP_400_BAD_REQUEST,
            code="EMPTY_FILE",
            message="Uploaded file is empty.",
        )
    if len(payload) > MAX_IMAGE_BYTES:
        raise AppException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            code="IMAGE_TOO_LARGE",
            message="Profile image must not exceed 2 MB.",
        )
    if not _has_valid_image_signature(content_type, payload):
        raise AppException(
            status_code=status.HTTP_400_BAD_REQUEST,
            code="INVALID_IMAGE_SIGNATURE",
            message="File binary content does not match declared JPEG/PNG/WebP format.",
        )

    settings = get_settings()
    if not settings.supabase_url or not settings.supabase_service_role_key:
        raise AppException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            code="STORAGE_NOT_CONFIGURED",
            message="Supabase Storage credentials are not configured in environment variables.",
        )

    ext = ALLOWED_CONTENT_TYPES[content_type]
    object_path = f"students/{student_id}/{uuid.uuid4().hex}.{ext}"
    base_url = settings.supabase_url.rstrip("/")
    bucket = settings.supabase_storage_bucket
    upload_url = f"{base_url}/storage/v1/object/{bucket}/{object_path}"

    async with httpx.AsyncClient(timeout=15.0) as client:
        response = await client.post(
            upload_url,
            headers={
                "Authorization": f"Bearer {settings.supabase_service_role_key}",
                "apikey": settings.supabase_service_role_key,
                "Content-Type": content_type,
                "x-upsert": "true",
            },
            content=payload,
        )
        if response.status_code >= 400:
            raise AppException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                code="STORAGE_UPLOAD_FAILED",
                message="Failed to store profile image in Supabase Storage.",
                details=response.text[:300],
            )

    return f"{base_url}/storage/v1/object/public/{bucket}/{object_path}"
