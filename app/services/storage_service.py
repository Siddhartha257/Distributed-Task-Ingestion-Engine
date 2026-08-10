import os
import logging
import aiofiles
from fastapi import UploadFile
from app.core.config import settings

logger = logging.getLogger("omnidoc.services.storage")

ALLOWED_EXTENSIONS = {"pdf", "pptx", "docx", "xlsx"}

try:
    from google.cloud import storage as gcs_storage
    GCS_AVAILABLE = True
except ImportError:
    GCS_AVAILABLE = False


def get_file_extension(filename: str) -> str:
    return filename.split(".")[-1].lower() if "." in filename else ""


def is_allowed_file(filename: str) -> bool:
    ext = get_file_extension(filename)
    return ext in ALLOWED_EXTENSIONS


async def save_uploaded_file(file: UploadFile, document_id: str) -> tuple[str, str, int]:
    ext = get_file_extension(file.filename)
    stored_filename = f"{document_id}.{ext}"

    if settings.GCS_BUCKET_NAME and GCS_AVAILABLE:
        try:
            client = gcs_storage.Client()
            bucket = client.bucket(settings.GCS_BUCKET_NAME)
            blob = bucket.blob(stored_filename)

            content = await file.read()
            blob.upload_from_string(content, content_type=file.content_type)
            size_bytes = len(content)

            gcs_uri = f"gs://{settings.GCS_BUCKET_NAME}/{stored_filename}"
            return gcs_uri, ext, size_bytes
        except Exception as e:
            logger.warning(f"GCS upload failed: {e}. Falling back to local storage.")

    os.makedirs(settings.STORAGE_DIR, exist_ok=True)
    file_path = os.path.join(settings.STORAGE_DIR, stored_filename)

    size_bytes = 0
    await file.seek(0)
    async with aiofiles.open(file_path, "wb") as out_file:
        while chunk := await file.read(1024 * 1024):
            await out_file.write(chunk)
            size_bytes += len(chunk)

    return file_path, ext, size_bytes