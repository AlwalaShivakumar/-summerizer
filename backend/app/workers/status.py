from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncGenerator
from datetime import datetime, timezone
from typing import Any

import redis
import redis.asyncio as aredis

from app.core.config import get_settings


def publish_job_event(job_id: str, event: dict[str, Any]) -> None:
    s = get_settings()
    r = redis.Redis.from_url(s.redis_url)
    payload = {
        **event,
        "job_id": job_id,
        "ts": datetime.now(timezone.utc).isoformat(),
    }
    r.publish(f"job:{job_id}", json.dumps(payload))


async def subscribe_job_events(job_id: str) -> AsyncGenerator[dict[str, Any], None]:
    s = get_settings()
    r = aredis.Redis.from_url(s.redis_url)
    pubsub = r.pubsub()
    await pubsub.subscribe(f"job:{job_id}")

    try:
        while True:
            msg = await pubsub.get_message(ignore_subscribe_messages=True, timeout=1.0)
            if msg and msg.get("type") == "message":
                data = msg.get("data")
                if isinstance(data, (bytes, bytearray)):
                    data = data.decode("utf-8", errors="replace")
                try:
                    yield json.loads(data)
                except Exception:
                    yield {"job_id": job_id, "event": "unparseable"}
            else:
                await asyncio.sleep(0.05)
    finally:
        await pubsub.unsubscribe(f"job:{job_id}")
        await pubsub.close()
        await r.close()
