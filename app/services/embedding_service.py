import logging
from typing import List, Dict, Any
from concurrent.futures import ThreadPoolExecutor, as_completed
from google import genai
from app.core.config import settings

logger = logging.getLogger("omnidoc.services.embedding")

EMBEDDING_MODEL_NAME = "gemini-embedding-001"


def generate_embedding(text: str, dimension: int = 768) -> List[float]:
    if not text.strip():
        return [0.0] * dimension

    try:
        client = genai.Client(api_key=settings.GEMINI_API_KEY)
        response = client.models.embed_content(
            model=EMBEDDING_MODEL_NAME,
            contents=text,
            config={"output_dimensionality": dimension}
        )
        if response and hasattr(response, "embeddings") and response.embeddings:
            return response.embeddings[0].values
    except Exception as e:
        logger.error(f"Gemini Embedding API error: {e}")
        raise e

    return [0.0] * dimension


def _process_single_batch(client: genai.Client, batch: List[Dict[str, Any]], dimension: int = 768) -> None:
    texts = [c.get("text_content", "") for c in batch]
    try:
        response = client.models.embed_content(
            model=EMBEDDING_MODEL_NAME,
            contents=texts,
            config={"output_dimensionality": dimension}
        )

        if response and hasattr(response, "embeddings") and len(response.embeddings) == len(batch):
            for chunk, emb_obj in zip(batch, response.embeddings):
                chunk["embedding"] = emb_obj.values
    except Exception as e:
        logger.error(f"Batch embedding error: {e}")
        raise e


def generate_embeddings_batch(
    chunks: List[Dict[str, Any]],
    batch_size: int = 10,
    max_workers: int = 5,
    dimension: int = 768
) -> List[Dict[str, Any]]:
    if not chunks:
        return []

    logger.info(f"Generating embeddings for {len(chunks)} chunks...")
    client = genai.Client(api_key=settings.GEMINI_API_KEY)
    batches = [chunks[i : i + batch_size] for i in range(0, len(chunks), batch_size)]

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = [executor.submit(_process_single_batch, client, batch, dimension) for batch in batches]
        for future in as_completed(futures):
            future.result()

    logger.info(f"Generated embeddings for {len(chunks)} chunks.")
    return chunks
