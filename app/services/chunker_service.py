import logging
from typing import List, Dict, Any
import tiktoken

logger = logging.getLogger("omnidoc.services.chunker")

tokenizer = tiktoken.get_encoding("cl100k_base")


def count_tokens(text: str) -> int:
    if not text:
        return 0
    return len(tokenizer.encode(text))


def chunk_text_sliding_window(
    text: str,
    page_or_slide: int,
    start_chunk_idx: int = 0,
    target_tokens: int = 1000,
    overlap_tokens: int = 150
) -> List[Dict[str, Any]]:
    if not text.strip():
        return []

    tokens = tokenizer.encode(text)
    total_tokens = len(tokens)
    chunks = []
    chunk_idx = start_chunk_idx

    if total_tokens <= target_tokens:
        return [
            {
                "chunk_index": chunk_idx,
                "text_content": text,
                "token_count": total_tokens,
                "page_or_slide": page_or_slide,
            }
        ]

    step_size = target_tokens - overlap_tokens
    for i in range(0, total_tokens, step_size):
        chunk_tokens = tokens[i : i + target_tokens]
        chunk_str = tokenizer.decode(chunk_tokens)
        
        chunks.append({
            "chunk_index": chunk_idx,
            "text_content": chunk_str,
            "token_count": len(chunk_tokens),
            "page_or_slide": page_or_slide,
        })
        chunk_idx += 1

        if i + target_tokens >= total_tokens:
            break

    return chunks
