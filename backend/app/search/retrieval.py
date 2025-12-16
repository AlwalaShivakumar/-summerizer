from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.embeddings import embed_query
from app.db.models import TranscriptSegment


async def search_segments(*, db: AsyncSession, job_id: str, query: str, limit: int):
    q = (query or "").strip()
    if not q:
        return []

    # 1) Keyword search
    rows = (
        await db.execute(
            select(TranscriptSegment)
            .where(TranscriptSegment.job_id == job_id)
            .where(TranscriptSegment.text.ilike(f"%{q}%"))
            .order_by(TranscriptSegment.start_ms.asc())
            .limit(limit)
        )
    ).scalars().all()

    hits = [
        {
            "start_ms": r.start_ms,
            "end_ms": r.end_ms,
            "text": r.text,
            "score": None,
        }
        for r in rows
    ]

    if len(hits) >= min(limit, 5):
        return hits

    # 2) Semantic fallback (requires embeddings)
    emb = await embed_query(q)
    if emb is None:
        return hits

    dist_expr = TranscriptSegment.embedding.cosine_distance(emb).label("dist")
    sem_rows = (
        await db.execute(
            select(TranscriptSegment, dist_expr)
            .where(TranscriptSegment.job_id == job_id)
            .where(TranscriptSegment.embedding.is_not(None))
            .order_by(dist_expr.asc())
            .limit(limit)
        )
    ).all()

    for seg, dist in sem_rows:
        hits.append(
            {
                "start_ms": seg.start_ms,
                "end_ms": seg.end_ms,
                "text": seg.text,
                "score": float(1.0 - dist) if dist is not None else None,
            }
        )

    return hits[:limit]
