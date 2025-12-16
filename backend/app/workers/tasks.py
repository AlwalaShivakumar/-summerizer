from __future__ import annotations

import asyncio

from app.workers.celery_app import celery_app


def enqueue_process_job(job_id: str) -> None:
    celery_app.send_task("app.workers.tasks.process_job", args=[job_id])


@celery_app.task(name="app.workers.tasks.process_job", bind=True, max_retries=3, default_retry_delay=30)
def process_job(self, job_id: str):
    try:
        # Create fresh event loop for each task to avoid conflicts
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            loop.run_until_complete(_process_job_async(job_id))
        finally:
            loop.close()
    except Exception as exc:
        raise self.retry(exc=exc)


async def _process_job_async(job_id: str) -> None:
    from app.workers.pipeline import run_pipeline

    await run_pipeline(job_id)
