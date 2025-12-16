from __future__ import annotations

import json

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import router as api_router
from app.core.config import get_settings
from app.db.session import init_db
from app.workers.status import subscribe_job_events


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(title="SUMMERIZER API", version="0.1.0")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[o.strip() for o in settings.cors_origins.split(",") if o.strip()],
        allow_credentials=True,
        allow_methods=["*"] ,
        allow_headers=["*"],
    )

    app.include_router(api_router)

    @app.get("/healthz")
    async def healthz():
        return {"ok": True}

    @app.on_event("startup")
    async def _startup() -> None:
        await init_db()

    @app.websocket("/ws/jobs/{job_id}")
    async def ws_job_status(ws: WebSocket, job_id: str):
        await ws.accept()
        try:
            async for event in subscribe_job_events(job_id):
                await ws.send_text(json.dumps(event))
        except WebSocketDisconnect:
            return

    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=False)
