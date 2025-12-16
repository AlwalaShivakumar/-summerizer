from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.rag import answer_with_rag
from app.api.deps import get_current_user
from app.api.schemas import ChatRequest, ChatResponse
from app.db.models import Job, User
from app.db.session import get_db

router = APIRouter()


@router.post("/", response_model=ChatResponse)
async def chat(payload: ChatRequest, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    job = await db.get(Job, payload.job_id)
    if not job or job.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")

    result = await answer_with_rag(db=db, job_id=payload.job_id, message=payload.message)
    return ChatResponse(answer=result["answer"], citations=result.get("citations", []))
