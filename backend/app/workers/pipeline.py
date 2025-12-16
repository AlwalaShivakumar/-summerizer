from __future__ import annotations

import os
import tempfile
from datetime import datetime, timezone

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.embeddings import embed_texts
from app.ai.summarize import extract_action_items, extract_chapters, summarize_transcript
from app.core.config import get_settings
from app.db.models import ActionItem, Job, JobStatus, OutputFormat, Summary, SummaryVariant, TranscriptSegment
from app.db.session import AsyncSessionLocal
from app.media.captions import write_vtt
from app.media.ffmpeg import extract_audio_wav
from app.media.s3 import download_to_file, upload_file
from app.media.youtube import download_youtube_audio
from app.workers.status import publish_job_event


async def _set_status(db: AsyncSession, job: Job, *, status: JobStatus, stage: str, progress: int):
    job.status = status
    job.stage = stage
    job.progress = progress
    job.updated_at = datetime.now(timezone.utc)
    await db.commit()
    publish_job_event(job.id, {"status": status.value, "stage": stage, "progress": progress})


async def run_pipeline(job_id: str) -> None:
    settings = get_settings()

    async with AsyncSessionLocal() as db:
        job = await db.get(Job, job_id)
        if not job:
            return

        try:
            await _set_status(db, job, status=JobStatus.running, stage="starting", progress=5)

            with tempfile.TemporaryDirectory() as td:
                src_path = os.path.join(td, "source")
                wav_path = os.path.join(td, "audio.wav")
                vtt_path = os.path.join(td, "captions.vtt")

                if job.source_type == "youtube":
                    await _set_status(db, job, status=JobStatus.running, stage="downloading_youtube", progress=10)
                    src_path = download_youtube_audio(job.source_url or "", src_path)
                else:
                    if not job.object_key:
                        raise RuntimeError("Missing object key for upload job")
                    await _set_status(db, job, status=JobStatus.running, stage="downloading_media", progress=10)
                    download_to_file(object_key=job.object_key, local_path=src_path)

                await _set_status(db, job, status=JobStatus.running, stage="extracting_audio", progress=20)
                extract_audio_wav(input_path=src_path, output_path=wav_path)

                await _set_status(db, job, status=JobStatus.running, stage="transcribing", progress=35)
                segments, language = await _transcribe(wav_path)

                # Replace existing segments for idempotency (resume/retry)
                await db.execute(delete(TranscriptSegment).where(TranscriptSegment.job_id == job.id))
                db.add_all(
                    [
                        TranscriptSegment(
                            job_id=job.id,
                            start_ms=s["start_ms"],
                            end_ms=s["end_ms"],
                            text=s["text"],
                        )
                        for s in segments
                        if s.get("text")
                    ]
                )
                job.language = language
                await db.commit()

                await _set_status(db, job, status=JobStatus.running, stage="captions", progress=45)
                write_vtt(segments=segments, out_path=vtt_path)
                captions_key = f"users/{job.user_id}/jobs/{job.id}/captions.vtt"
                upload_file(local_path=vtt_path, object_key=captions_key, content_type="text/vtt")
                job.artifacts = {**(job.artifacts or {}), "captions_vtt_key": captions_key}
                await db.commit()

                # Summaries + action items + chapters
                await _set_status(db, job, status=JobStatus.running, stage="summarizing", progress=60)
                transcript_text = "\n".join([f"[{s['start_ms']}ms] {s['text']}" for s in segments])

                await db.execute(delete(Summary).where(Summary.job_id == job.id))
                for variant in [SummaryVariant.short, SummaryVariant.medium, SummaryVariant.detailed]:
                    for fmt in [
                        OutputFormat.bullets,
                        OutputFormat.paragraphs,
                        OutputFormat.meeting_minutes,
                        OutputFormat.study_notes,
                        OutputFormat.blog_draft,
                        OutputFormat.social_snippets,
                    ]:
                        content = await summarize_transcript(transcript=transcript_text, variant=variant, fmt=fmt)
                        db.add(Summary(job_id=job.id, variant=variant, format=fmt, content=content))
                await db.commit()

                await db.execute(delete(ActionItem).where(ActionItem.job_id == job.id))
                for item in await extract_action_items(transcript=transcript_text):
                    db.add(
                        ActionItem(
                            job_id=job.id,
                            text=str(item.get("text") or "").strip(),
                            owner=item.get("owner"),
                            due_date=item.get("due_date"),
                        )
                    )
                chapters = await extract_chapters(transcript=transcript_text)
                job.artifacts = {**(job.artifacts or {}), "chapters": chapters}
                await db.commit()

                # Embeddings
                await _set_status(db, job, status=JobStatus.running, stage="embedding", progress=85)
                seg_rows = (
                    await db.execute(
                        select(TranscriptSegment)
                        .where(TranscriptSegment.job_id == job.id)
                        .order_by(TranscriptSegment.start_ms.asc())
                    )
                ).scalars().all()

                texts = [s.text for s in seg_rows]
                if settings.openai_api_key and texts:
                    embeddings = await embed_texts(texts)
                    for seg, emb in zip(seg_rows, embeddings, strict=False):
                        seg.embedding = emb
                    await db.commit()

                await _set_status(db, job, status=JobStatus.succeeded, stage="done", progress=100)
        except Exception as exc:
            job.status = JobStatus.failed
            job.stage = "failed"
            job.error_message = str(exc)
            job.updated_at = datetime.now(timezone.utc)
            await db.commit()
            publish_job_event(job.id, {"status": JobStatus.failed.value, "stage": "failed", "progress": job.progress})
            raise


async def _transcribe(wav_path: str):
    from faster_whisper import WhisperModel

    s = get_settings()

    model = WhisperModel(s.whisper_model, device="cpu", compute_type="int8")
    segments_iter, info = model.transcribe(wav_path, vad_filter=True)

    segments = []
    for seg in segments_iter:
        segments.append(
            {
                "start_ms": int(seg.start * 1000),
                "end_ms": int(seg.end * 1000),
                "text": (seg.text or "").strip(),
            }
        )

    return segments, getattr(info, "language", None)
