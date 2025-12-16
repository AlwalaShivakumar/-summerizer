from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.api.schemas import (
    MultipartCompleteRequest,
    MultipartInitRequest,
    MultipartInitResponse,
    MultipartPartUrlRequest,
    MultipartPartUrlResponse,
)
from app.core.config import get_settings
from app.db.models import Job, JobStatus, User
from app.db.session import get_db
from app.media.s3 import (
    complete_multipart_upload,
    create_multipart_upload,
    presign_upload_part,
)

router = APIRouter()


@router.post("/multipart/init", response_model=MultipartInitResponse)
async def multipart_init(
    payload: MultipartInitRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    settings = get_settings()

    if payload.size_bytes <= 0 or payload.size_bytes > settings.max_upload_bytes:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid file size")

    if payload.content_type not in {"video/mp4", "audio/mpeg", "audio/wav", "audio/x-wav"}:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported content type")

    object_key = f"users/{user.id}/uploads/{payload.filename}"

    job = Job(
        user_id=user.id,
        status=JobStatus.uploading,
        stage="uploading",
        progress=0,
        source_type="upload",
        object_key=object_key,
        original_filename=payload.filename,
        content_type=payload.content_type,
    )

    db.add(job)
    await db.commit()
    await db.refresh(job)

    upload_id = create_multipart_upload(object_key=object_key, content_type=payload.content_type)

    return MultipartInitResponse(
        job_id=job.id,
        object_key=object_key,
        upload_id=upload_id,
        part_size_bytes=settings.multipart_part_size_bytes,
    )


@router.post("/multipart/part-url", response_model=MultipartPartUrlResponse)
async def multipart_part_url(
    payload: MultipartPartUrlRequest,
    user: User = Depends(get_current_user),
):
    if not payload.object_key.startswith(f"users/{user.id}/"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")

    url = presign_upload_part(object_key=payload.object_key, upload_id=payload.upload_id, part_number=payload.part_number)
    return MultipartPartUrlResponse(presigned_url=url)


@router.post("/multipart/complete")
async def multipart_complete(
    payload: MultipartCompleteRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    job = await db.get(Job, payload.job_id)
    if not job or job.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")

    if job.object_key != payload.object_key:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Object key mismatch")

    complete_multipart_upload(object_key=payload.object_key, upload_id=payload.upload_id, parts=payload.parts)

    job.status = JobStatus.created
    job.stage = "uploaded"
    job.progress = 5
    await db.commit()

    return {"ok": True, "job_id": job.id}
