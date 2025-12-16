from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.api.schemas import JobResponse
from app.db.models import ActionItem, Job, Summary, User
from app.db.session import get_db
from app.media.s3 import presign_get
from app.workers.tasks import enqueue_process_job

router = APIRouter()


@router.get("/", response_model=list[JobResponse])
async def list_jobs(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    rows = (await db.execute(select(Job).where(Job.user_id == user.id).order_by(Job.created_at.desc()))).scalars().all()
    return [
        JobResponse(
            id=j.id,
            status=j.status.value,
            progress=j.progress,
            stage=j.stage,
            error_message=j.error_message,
            source_type=j.source_type,
            created_at=j.created_at.isoformat(),
        )
        for j in rows
    ]


@router.get("/{job_id}")
async def get_job(job_id: str, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    job = await db.get(Job, job_id)
    if not job or job.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")

    summaries = (
        await db.execute(select(Summary).where(Summary.job_id == job.id))
    ).scalars().all()
    action_items = (
        await db.execute(select(ActionItem).where(ActionItem.job_id == job.id))
    ).scalars().all()

    captions_key = job.artifacts.get("captions_vtt_key") if job.artifacts else None
    captions_url = presign_get(captions_key) if captions_key else None

    return {
        "job": {
            "id": job.id,
            "status": job.status.value,
            "progress": job.progress,
            "stage": job.stage,
            "error_message": job.error_message,
            "source_type": job.source_type,
            "created_at": job.created_at.isoformat(),
        },
        "summaries": [
            {
                "variant": s.variant.value,
                "format": s.format.value,
                "content": s.content,
            }
            for s in summaries
        ],
        "action_items": [
            {
                "text": a.text,
                "owner": a.owner,
                "due_date": a.due_date,
            }
            for a in action_items
        ],
        "chapters": job.artifacts.get("chapters", []) if job.artifacts else [],
        "captions_vtt_url": captions_url,
    }


@router.post("/{job_id}/start")
async def start_job(job_id: str, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    job = await db.get(Job, job_id)
    if not job or job.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")

    enqueue_process_job(job_id)
    return {"ok": True}


@router.post("/youtube")
async def create_youtube_job(payload: dict, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    url = (payload.get("url") or "").strip()
    if not url.startswith("http"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid URL")

    job = Job(user_id=user.id, source_type="youtube", source_url=url, stage="queued", progress=0)
    db.add(job)
    await db.commit()
    await db.refresh(job)

    enqueue_process_job(job.id)
    return {"ok": True, "job_id": job.id}
