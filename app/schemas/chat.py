from typing import List, Optional
from pydantic import BaseModel, Field


# --- Chat Request Payload Schema ---
class ChatQueryRequest(BaseModel):
    query: str = Field(..., description="User question or query string")
    session_id: Optional[str] = Field(default=None, description="Workspace session ID to restrict search to documents uploaded in this session")
    document_ids: Optional[List[str]] = Field(default=None, description="Optional filter by specific document IDs")
    use_reranker: bool = Field(default=True, description="Enable Stage 2 BAAI BGE Neural Reranker")
    top_k_vector: int = Field(default=15, ge=1, le=50, description="Stage 1 vector candidate retrieval count")
    top_k_rerank: int = Field(default=3, ge=1, le=10, description="Stage 2 BGE Reranker top chunk selection count")


# --- Citation Model ---
class Citation(BaseModel):
    document_name: str = Field(..., description="Name of source document file")
    page_or_slide: int = Field(..., description="Exact page or slide number cited")
    relevance_score: float = Field(default=0.95, description="Relevance score (0.00 to 1.00)")
    reranker_score: float = Field(default=0.95, description="Relevance score (0.00 to 1.00)")
    snippet: str = Field(..., description="Relevant text snippet extracted from document")


# --- Chat Response Payload Schema ---
class ChatQueryResponse(BaseModel):
    query: str
    session_id: Optional[str] = None
    answer: str
    citations: List[Citation]
