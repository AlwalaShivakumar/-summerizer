from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.api.schemas import SearchRequest, SearchResponse
from app.db.models import Job, User
from app.db.session import get_db
from app.search.retrieval import search_segments

router = APIRouter()


@router.post("/", response_model=SearchResponse)
async def search(payload: SearchRequest, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    job = await db.get(Job, payload.job_id)
    if not job or job.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")

    hits = await search_segments(db=db, job_id=payload.job_id, query=payload.query, limit=payload.limit)
    return SearchResponse(hits=hits)
