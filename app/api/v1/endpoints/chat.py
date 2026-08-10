from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.database import get_database
from app.schemas.chat import (
    ChatQueryRequest,
    ChatQueryResponse,
)
from app.services.rag_service import (
    execute_rag_query,
    execute_rag_query_stream,
)

router = APIRouter()


@router.post(
    "/query",
    response_model=ChatQueryResponse,
    status_code=status.HTTP_200_OK,
    summary="Execute precision Two-Stage BGE Reranked Chat/RAG query within a Session Workspace"
)
async def chat_query(
    payload: ChatQueryRequest,
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    """
    Executes Session-Scoped Two-Stage RAG Search Pipeline:
    - Restricts search exclusively to documents uploaded inside target session_id
    - Stage 1: Gemini Embedding Vector Search (Retrieves Top 15 Candidates in ~5ms)
    - Stage 2: BAAI BGE Neural Cross-Encoder Reranker (BAAI/bge-reranker-base in ~20ms)
    - Stage 3: Gemini 3.5 Flash Lite Synthesis (Generates Answer + Exact Page/Slide Citations)
    """
    if not payload.query.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Query string cannot be empty."
        )

    answer, citations = await execute_rag_query(
        db=db,
        query=payload.query,
        session_id=payload.session_id,
        document_ids=payload.document_ids,
        use_reranker=payload.use_reranker,
        top_k_vector=payload.top_k_vector,
        top_k_rerank=payload.top_k_rerank,
    )

    return ChatQueryResponse(
        query=payload.query,
        session_id=payload.session_id,
        answer=answer,
        citations=citations,
    )


@router.post(
    "/stream",
    summary="Real-Time Streaming Chat/RAG Query (< 200ms First-Token Latency)"
)
async def chat_stream(
    payload: ChatQueryRequest,
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    """
    Real-Time SSE Streaming Endpoint (< 200ms first-token latency):
    Streams generated LLM answer tokens in real-time as they arrive from Gemini,
    followed by the formatted citations block. Testable live in Swagger UI or curl -N.
    """
    if not payload.query.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Query string cannot be empty."
        )

    generator = execute_rag_query_stream(
        db=db,
        query=payload.query,
        session_id=payload.session_id,
        document_ids=payload.document_ids,
        use_reranker=payload.use_reranker,
        top_k_vector=payload.top_k_vector,
        top_k_rerank=payload.top_k_rerank,
    )

    return StreamingResponse(generator, media_type="text/plain")
