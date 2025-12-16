from __future__ import annotations

from fastapi import APIRouter

from app.api.routes import auth, chat, jobs, search, uploads

router = APIRouter(prefix="/v1")

router.include_router(auth.router, tags=["auth"], prefix="/auth")
router.include_router(uploads.router, tags=["uploads"], prefix="/uploads")
router.include_router(jobs.router, tags=["jobs"], prefix="/jobs")
router.include_router(search.router, tags=["search"], prefix="/search")
router.include_router(chat.router, tags=["chat"], prefix="/chat")
