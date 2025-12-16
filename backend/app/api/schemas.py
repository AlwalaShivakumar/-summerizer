from __future__ import annotations

from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class MeResponse(BaseModel):
    id: str
    email: EmailStr
    role: str


class MultipartInitRequest(BaseModel):
    filename: str
    content_type: str
    size_bytes: int


class MultipartInitResponse(BaseModel):
    job_id: str
    object_key: str
    upload_id: str
    part_size_bytes: int


class MultipartPartUrlRequest(BaseModel):
    object_key: str
    upload_id: str
    part_number: int


class MultipartPartUrlResponse(BaseModel):
    presigned_url: str


class MultipartCompleteRequest(BaseModel):
    job_id: str
    object_key: str
    upload_id: str
    parts: list[dict]


class JobResponse(BaseModel):
    id: str
    status: str
    progress: int
    stage: str
    error_message: str | None
    source_type: str
    created_at: str


class SearchRequest(BaseModel):
    job_id: str
    query: str
    limit: int = 20


class SearchHit(BaseModel):
    start_ms: int
    end_ms: int
    text: str
    score: float | None = None


class SearchResponse(BaseModel):
    hits: list[SearchHit]


class ChatRequest(BaseModel):
    job_id: str
    message: str


class ChatResponse(BaseModel):
    answer: str
    citations: list[SearchHit] = []
