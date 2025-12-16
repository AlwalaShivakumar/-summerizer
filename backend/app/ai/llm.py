from __future__ import annotations

import google.generativeai as genai
from openai import AsyncOpenAI

from app.core.config import get_settings


def get_openai_client() -> AsyncOpenAI:
    s = get_settings()
    if not s.openai_api_key:
        raise RuntimeError("OPENAI_API_KEY is not set")
    return AsyncOpenAI(api_key=s.openai_api_key)


async def chat_completion(*, system: str, user: str) -> str:
    s = get_settings()
    
    # Prefer Google Gemini if available
    if s.google_api_key:
        genai.configure(api_key=s.google_api_key)
        model = genai.GenerativeModel(s.gemini_model)
        prompt = f"{system}\n\n{user}"
        response = model.generate_content(prompt)
        return response.text
    
    # Fallback to OpenAI
    if s.openai_api_key:
        client = get_openai_client()
        resp = await client.chat.completions.create(
            model=s.openai_model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            temperature=0.2,
        )
        return resp.choices[0].message.content or ""
    
    raise RuntimeError("No LLM API key configured (GOOGLE_API_KEY or OPENAI_API_KEY)")
