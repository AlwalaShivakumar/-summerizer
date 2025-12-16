from __future__ import annotations

import json

from app.ai.llm import chat_completion
from app.db.models import OutputFormat, SummaryVariant


def _variant_instructions(variant: SummaryVariant) -> str:
    if variant == SummaryVariant.short:
        return "Be concise."
    if variant == SummaryVariant.medium:
        return "Be moderately detailed."
    return "Be very detailed, but structured and scannable."


def _format_instructions(fmt: OutputFormat) -> str:
    return {
        OutputFormat.bullets: "Return bullet points only.",
        OutputFormat.paragraphs: "Return short paragraphs with headings.",
        OutputFormat.meeting_minutes: "Return meeting minutes: agenda, decisions, blockers, next steps.",
        OutputFormat.study_notes: "Return study notes: key concepts, definitions, examples, recap questions.",
        OutputFormat.blog_draft: "Return a blog draft with title, outline, sections, and conclusion.",
        OutputFormat.social_snippets: "Return 5-10 social snippets with hooks and a CTA.",
    }[fmt]


async def summarize_transcript(*, transcript: str, variant: SummaryVariant, fmt: OutputFormat) -> str:
    system = (
        "You are a senior analyst. Produce a faithful summary of a transcript. "
        "Do not invent facts. If the transcript is unclear, say so. "
        "Preserve important numbers, names, and actionables."
    )
    user = (
        f"VARIANT: {variant.value}\n"
        f"FORMAT: {fmt.value}\n"
        f"INSTRUCTIONS: {_variant_instructions(variant)} {_format_instructions(fmt)}\n\n"
        "TRANSCRIPT:\n"
        f"{transcript}"
    )
    return (await chat_completion(system=system, user=user)).strip()


async def extract_action_items(*, transcript: str) -> list[dict]:
    system = "Extract action items from a transcript. Output JSON only."
    user = (
        "Return JSON array of action items: "
        "[{\"text\": string, \"owner\": string|null, \"due_date\": string|null}]\n\n"
        f"TRANSCRIPT:\n{transcript}"
    )
    raw = await chat_completion(system=system, user=user)
    try:
        data = json.loads(raw)
        if isinstance(data, list):
            return [x for x in data if isinstance(x, dict) and x.get("text")]
    except Exception:
        return []
    return []


async def extract_chapters(*, transcript: str) -> list[dict]:
    system = "Create chapter titles with approximate timestamps. Output JSON only."
    user = (
        "Return JSON array: [{\"start_ms\": number, \"title\": string, \"summary\": string}]. "
        "Use timestamps mentioned in the transcript when present; otherwise approximate.\n\n"
        f"TRANSCRIPT:\n{transcript}"
    )
    raw = await chat_completion(system=system, user=user)
    try:
        data = json.loads(raw)
        if isinstance(data, list):
            return [x for x in data if isinstance(x, dict) and x.get("title")]
    except Exception:
        return []
    return []
