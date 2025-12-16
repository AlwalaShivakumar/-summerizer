from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.llm import chat_completion
from app.search.retrieval import search_segments


async def answer_with_rag(*, db: AsyncSession, job_id: str, message: str):
    hits = await search_segments(db=db, job_id=job_id, query=message, limit=8)
    context = "\n\n".join(
        [
            f"[{h['start_ms']}–{h['end_ms']}ms] {h['text']}"
            for h in hits
        ]
    )

    system = (
        "You answer questions using provided transcript excerpts. "
        "If the answer is not in the excerpts, say you don't know."
    )
    user = (
        f"QUESTION:\n{message}\n\n"
        f"EXCERPTS:\n{context}\n\n"
        "Answer clearly and include any relevant timestamps you relied on."
    )

    answer = (await chat_completion(system=system, user=user)).strip()
    return {"answer": answer, "citations": hits}
