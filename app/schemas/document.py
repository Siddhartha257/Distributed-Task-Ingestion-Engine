from datetime import datetime
from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, Field


class JobStatusEnum(str, Enum):
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class CurrentStepEnum(str, Enum):
    IDLE = "idle"
    QUEUED = "queued"
    PARSING = "parsing"
    CHUNKING = "chunking"
    GENERATING_EMBEDDINGS = "generating_embeddings"
    STORING_VECTORS = "storing_vectors"
    COMPLETED = "completed"
    FAILED = "failed"


class DocumentJobInfo(BaseModel):
    job_id: str
    document_id: str
    filename: str
    file_type: str
    status: JobStatusEnum = JobStatusEnum.PENDING


class BatchUploadData(BaseModel):
    batch_id: str
    session_id: str
    total_documents: int
    jobs: List[DocumentJobInfo]


class BatchUploadResponse(BaseModel):
    status: int = 200
    message: str = "Batch accepted for background ingestion."
    data: BatchUploadData


class JobStatusResponse(BaseModel):
    job_id: str
    document_id: str
    session_id: Optional[str] = None
    status: JobStatusEnum
    progress_percentage: int = Field(ge=0, le=100)
    current_step: CurrentStepEnum
    total_chunks: int = 0
    processed_chunks: int = 0
    error: Optional[str] = None
    updated_at: datetime
