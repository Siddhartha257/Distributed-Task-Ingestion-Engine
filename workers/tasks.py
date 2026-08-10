import os
import time
import json
import logging
from pymongo import MongoClient
import redis

from app.core.config import settings
from app.services.parser_service import parse_document
from app.services.chunker_service import chunk_text_sliding_window
from app.services.embedding_service import generate_embeddings_batch

logger = logging.getLogger("omnidoc.worker.tasks")


def get_sync_db():
    client = MongoClient(settings.MONGODB_URL)
    return client[settings.DATABASE_NAME]


def get_sync_redis():
    return redis.Redis.from_url(settings.REDIS_URL, decode_responses=True)


def publish_job_event(r_client: redis.Redis, job_id: str, status_payload: dict):
    try:
        r_client.setex(f"job:{job_id}", 3600, json.dumps(status_payload))
        channel = f"job_status:{job_id}"
        r_client.publish(channel, json.dumps(status_payload))
    except Exception as e:
        logger.warning(f"Failed to publish Redis event for job {job_id}: {e}")


def process_document_task(
    document_id: str,
    session_id: str,
    job_id: str = None
):
    db = get_sync_db()
    r_client = get_sync_redis()
    
    if not job_id:
        job_id = document_id

    start_time = time.time()
    logger.info(f"Worker processing job '{job_id}' (Document: '{document_id}', Session: '{session_id}')")

    status_data = {
        "job_id": job_id,
        "document_id": document_id,
        "session_id": session_id,
        "status": "PROCESSING",
        "progress": 10,
        "total_chunks": 0,
        "error": None
    }
    publish_job_event(r_client, job_id, status_data)

    try:
        doc_record = db.documents.find_one({"_id": document_id})
        if not doc_record:
            raise FileNotFoundError(f"Document ID '{document_id}' not found.")

        file_path = doc_record["file_path"]
        file_type = doc_record["file_type"]

        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found at '{file_path}'.")

        pages = parse_document(file_path, file_type)
        if not pages:
            logger.warning(f"Document '{file_path}' returned 0 pages.")

        status_data["progress"] = 40
        publish_job_event(r_client, job_id, status_data)

        chunks = []
        chunk_counter = 0
        for page in pages:
            page_chunks = chunk_text_sliding_window(
                text=page["text"],
                page_or_slide=page["page_or_slide"],
                start_chunk_idx=chunk_counter
            )
            for c in page_chunks:
                c["document_id"] = document_id
                c["session_id"] = session_id
                c["_id"] = f"{document_id}_chunk_{c['chunk_index']}"
            chunks.extend(page_chunks)
            chunk_counter += len(page_chunks)

        logger.info(f"Generated {len(chunks)} chunks from {len(pages)} pages.")

        status_data["progress"] = 70
        status_data["total_chunks"] = len(chunks)
        publish_job_event(r_client, job_id, status_data)

        if chunks:
            chunks = generate_embeddings_batch(chunks)
            db.chunks.delete_many({"document_id": document_id})
            db.chunks.insert_many(chunks, ordered=False)

        processing_duration = round(time.time() - start_time, 2)

        db.documents.update_one(
            {"_id": document_id},
            {
                "$set": {
                    "status": "COMPLETED",
                    "chunk_count": len(chunks),
                    "processing_time_sec": processing_duration
                }
            }
        )

        status_data["status"] = "COMPLETED"
        status_data["progress"] = 100
        status_data["processing_time_sec"] = processing_duration
        publish_job_event(r_client, job_id, status_data)

        logger.info(f"Job '{job_id}' completed in {processing_duration}s.")

    except Exception as e:
        logger.error(f"Job '{job_id}' failed: {str(e)}", exc_info=True)
        status_data["status"] = "FAILED"
        status_data["error"] = str(e)
        publish_job_event(r_client, job_id, status_data)

        db.documents.update_one(
            {"_id": document_id},
            {"$set": {"status": "FAILED", "error": str(e)}}
        )
