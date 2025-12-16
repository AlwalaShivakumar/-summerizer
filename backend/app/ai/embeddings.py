from __future__ import annotations

import google.generativeai as genai
from openai import AsyncOpenAI

from app.core.config import get_settings


async def _openai_client() -> AsyncOpenAI:
    s = get_settings()
    if not s.openai_api_key:
        raise RuntimeError("OPENAI_API_KEY is not set")
    return AsyncOpenAI(api_key=s.openai_api_key)


async def embed_texts(texts: list[str]) -> list[list[float]]:
    s = get_settings()
    
    # Prefer Google embeddings if available
    if s.google_api_key:
        genai.configure(api_key=s.google_api_key)
        embeddings = []
        for text in texts:
            result = genai.embed_content(
                model=s.gemini_embeddings_model,
                content=text,
                task_type="retrieval_document"
            )
            embeddings.append(result["embedding"])
        return embeddings
    
    # Fallback to OpenAI
    if s.openai_api_key:
        client = await _openai_client()
        resp = await client.embeddings.create(model=s.openai_embeddings_model, input=texts)
        return [d.embedding for d in resp.data]
    
    return []


async def embed_query(query: str) -> list[float] | None:
    s = get_settings()
    
    # Prefer Google embeddings if available
    if s.google_api_key:
        genai.configure(api_key=s.google_api_key)
        result = genai.embed_content(
            model=s.gemini_embeddings_model,
            content=query,
            task_type="retrieval_query"
        )
        return result["embedding"]
    
    # Fallback to OpenAI
    if s.openai_api_key:
        client = await _openai_client()
        resp = await client.embeddings.create(model=s.openai_embeddings_model, input=[query])
        return resp.data[0].embedding
    
    return None
