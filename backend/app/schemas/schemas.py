from datetime import datetime
from typing import Any
from pydantic import BaseModel, EmailStr


# ── Users ─────────────────────────────────────────────────────────────

class UserOut(BaseModel):
    id: str
    email: str
    name: str
    created_at: datetime

    model_config = {"from_attributes": True}


# ── Projects ──────────────────────────────────────────────────────────

class ProjectCreate(BaseModel):
    name: str
    description: str = ""


class ProjectUpdate(BaseModel):
    name: str | None = None
    description: str | None = None


class ProjectOut(BaseModel):
    id: str
    name: str
    description: str
    owner_id: str
    created_at: datetime

    model_config = {"from_attributes": True}


# ── Chat ──────────────────────────────────────────────────────────────

class ChatRequest(BaseModel):
    message: str
    conversation_id: str | None = None
    project_id: str | None = None
    stream: bool = True


class ChatResponse(BaseModel):
    conversation_id: str
    message_id: str
    content: str
    input_tokens: int
    output_tokens: int
    latency_ms: float


class ConversationOut(BaseModel):
    id: str
    title: str
    created_at: datetime

    model_config = {"from_attributes": True}


class MessageOut(BaseModel):
    id: str
    role: str
    content: str
    input_tokens: int
    output_tokens: int
    created_at: datetime

    model_config = {"from_attributes": True}


# ── RAG / Documents ───────────────────────────────────────────────────

class DocumentOut(BaseModel):
    id: str
    filename: str
    status: str
    chunk_count: int
    file_size_bytes: int
    uploaded_at: datetime

    model_config = {"from_attributes": True}


class RAGQueryRequest(BaseModel):
    query: str
    project_id: str
    top_k: int = 5


class RAGQueryResponse(BaseModel):
    answer: str
    sources: list[dict[str, Any]]
    input_tokens: int
    output_tokens: int


# ── Agents / Workflows ────────────────────────────────────────────────

class WorkflowStartRequest(BaseModel):
    project_id: str
    user_request: str


class WorkflowOut(BaseModel):
    id: str
    project_id: str
    user_request: str
    status: str
    result_s3_key: str
    started_at: datetime
    completed_at: datetime | None = None

    model_config = {"from_attributes": True}


# ── Health ────────────────────────────────────────────────────────────

class HealthResponse(BaseModel):
    status: str
    version: str
    environment: str
