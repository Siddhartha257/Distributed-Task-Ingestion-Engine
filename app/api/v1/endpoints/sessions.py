import uuid
from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.database import get_database
from app.schemas.session import SessionCreateRequest, SessionResponse, DocumentSummary

router = APIRouter()


@router.post(
    "",
    response_model=SessionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new workspace session"
)
async def create_session(
    payload: SessionCreateRequest = SessionCreateRequest(),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    """Creates a new workspace session for isolated document uploads and querying."""
    session_id = f"sess_{uuid.uuid4().hex[:12]}"
    name = payload.name or f"Workspace Session ({session_id})"
    now = datetime.now(timezone.utc)

    session_record = {
        "_id": session_id,
        "name": name,
        "document_ids": [],
        "created_at": now,
        "updated_at": now,
    }

    await db.chat_sessions.insert_one(session_record)

    return SessionResponse(
        session_id=session_id,
        name=name,
        created_at=now,
        updated_at=now,
        total_documents=0,
        documents=[],
    )


@router.get(
    "",
    response_model=List[SessionResponse],
    status_code=status.HTTP_200_OK,
    summary="List all active workspace sessions"
)
async def list_sessions(
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    """Lists all workspace sessions and their document counts."""
    cursor = db.chat_sessions.find()
    sessions = await cursor.to_list(length=100)

    results = []
    for s in sessions:
        doc_ids = s.get("document_ids", [])
        docs = []
        if doc_ids:
            doc_cursor = db.documents.find({"_id": {"$in": doc_ids}})
            raw_docs = await doc_cursor.to_list(length=100)
            docs = [
                DocumentSummary(
                    document_id=d["_id"],
                    filename=d.get("filename", "unknown"),
                    file_type=d.get("file_type", "pdf"),
                    status=d.get("status", "PENDING"),
                    chunk_count=d.get("chunk_count", 0),
                    created_at=d.get("created_at", datetime.now(timezone.utc)),
                )
                for d in raw_docs
            ]

        results.append(
            SessionResponse(
                session_id=s["_id"],
                name=s.get("name", s["_id"]),
                created_at=s.get("created_at", datetime.now(timezone.utc)),
                updated_at=s.get("updated_at", datetime.now(timezone.utc)),
                total_documents=len(docs),
                documents=docs,
            )
        )

    return results


@router.get(
    "/{session_id}",
    response_model=SessionResponse,
    status_code=status.HTTP_200_OK,
    summary="Get details of a specific workspace session"
)
async def get_session(
    session_id: str,
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    """Retrieves session workspace info and all attached documents."""
    s = await db.chat_sessions.find_one({"_id": session_id})
    if not s:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Workspace session '{session_id}' not found."
        )

    doc_ids = s.get("document_ids", [])
    docs = []
    if doc_ids:
        doc_cursor = db.documents.find({"_id": {"$in": doc_ids}})
        raw_docs = await doc_cursor.to_list(length=100)
        docs = [
            DocumentSummary(
                document_id=d["_id"],
                filename=d.get("filename", "unknown"),
                file_type=d.get("file_type", "pdf"),
                status=d.get("status", "PENDING"),
                chunk_count=d.get("chunk_count", 0),
                created_at=d.get("created_at", datetime.now(timezone.utc)),
            )
            for d in raw_docs
        ]

    return SessionResponse(
        session_id=s["_id"],
        name=s.get("name", s["_id"]),
        created_at=s.get("created_at", datetime.now(timezone.utc)),
        updated_at=s.get("updated_at", datetime.now(timezone.utc)),
        total_documents=len(docs),
        documents=docs,
    )


@router.delete(
    "/{session_id}",
    status_code=status.HTTP_200_OK,
    summary="Delete a workspace session and all its documents"
)
async def delete_session(
    session_id: str,
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    """Deletes a workspace session, its document records, and stored vector chunks."""
    s = await db.chat_sessions.find_one({"_id": session_id})
    if not s:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Workspace session '{session_id}' not found."
        )

    # Delete session, document records, and vector chunks
    await db.chat_sessions.delete_one({"_id": session_id})
    await db.documents.delete_many({"session_id": session_id})
    await db.chunks.delete_many({"session_id": session_id})

    return {
        "status": 200,
        "message": f"Successfully deleted workspace session '{session_id}' and all associated documents & vector chunks."
    }
