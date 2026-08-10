from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class SessionCreateRequest(BaseModel):
    name: Optional[str] = Field(default=None, description="Optional custom name for the workspace session")


class DocumentSummary(BaseModel):
    document_id: str
    filename: str
    file_type: str
    status: str
    chunk_count: int = 0
    created_at: datetime


class SessionResponse(BaseModel):
    session_id: str
    name: str
    created_at: datetime
    updated_at: datetime
    total_documents: int = 0
    documents: List[DocumentSummary] = []
