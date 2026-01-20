"""
MedHelp Text Chunking
Splits text into overlapping chunks for embedding and retrieval.

Adapted from EDTREX NotebookLM.
"""

from __future__ import annotations

from typing import Dict, List

from django.conf import settings


def recursive_split(
    text: str,
    *,
    chunk_size: int = None,
    chunk_overlap: int = None
) -> List[str]:
    """
    Split text into overlapping chunks.
    
    Args:
        text: Text to split
        chunk_size: Maximum size of each chunk (default from settings)
        chunk_overlap: Overlap between chunks (default from settings)
        
    Returns:
        List of text chunks
    """
    if not text:
        return []
    
    if chunk_size is None:
        chunk_size = getattr(settings, 'CHUNK_SIZE', 1000)
    if chunk_overlap is None:
        chunk_overlap = getattr(settings, 'CHUNK_OVERLAP', 200)
    
    # Simple whitespace-preserving chunker with overlap
    chunks: List[str] = []
    start = 0
    length = len(text)
    
    while start < length:
        end = min(start + chunk_size, length)
        chunk = text[start:end]
        
        # Try to break at sentence or paragraph boundary
        if end < length:
            # Look for natural break points near the end
            for sep in ['\n\n', '\n', '. ', '! ', '? ']:
                last_sep = chunk.rfind(sep)
                if last_sep > chunk_size * 0.5:  # Only if past midpoint
                    chunk = chunk[:last_sep + len(sep)]
                    end = start + len(chunk)
                    break
        
        chunks.append(chunk.strip())
        
        if end >= length:
            break
        
        # Move start with overlap
        start = max(0, end - chunk_overlap)
    
    return [c for c in chunks if c]  # Filter empty chunks


def build_chunk_metadata(
    base_meta: Dict,
    *,
    page_number: int | None = None,
    timestamp_seconds: float | None = None
) -> Dict:
    """
    Build metadata dictionary for a chunk.
    
    Args:
        base_meta: Base metadata to extend
        page_number: Optional page number
        timestamp_seconds: Optional timestamp (for audio/video)
        
    Returns:
        Metadata dictionary
    """
    meta = dict(base_meta or {})
    
    if page_number is not None:
        meta['page_number'] = page_number
    if timestamp_seconds is not None:
        meta['timestamp_seconds'] = timestamp_seconds
    
    return meta


def estimate_chunk_count(text: str, chunk_size: int = None) -> int:
    """
    Estimate the number of chunks that will be created.
    
    Args:
        text: Text to estimate
        chunk_size: Chunk size (default from settings)
        
    Returns:
        Estimated number of chunks
    """
    if not text:
        return 0
    
    if chunk_size is None:
        chunk_size = getattr(settings, 'CHUNK_SIZE', 1000)
    
    overlap = getattr(settings, 'CHUNK_OVERLAP', 200)
    effective_size = chunk_size - overlap
    
    return max(1, (len(text) + effective_size - 1) // effective_size)
