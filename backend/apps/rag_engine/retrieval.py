"""
MedHelp RAG Retrieval
Vector similarity search for contextual retrieval.

Adapted from EDTREX NotebookLM with MedHelp namespace isolation.
"""

from __future__ import annotations

import logging
import math
from typing import Dict, List, Optional, Tuple

from django.conf import settings

from apps.reports.models import ReportChunk
from .embeddings import EmbeddingService

logger = logging.getLogger(__name__)


def _cosine(a: List[float], b: List[float]) -> float:
    """Calculate cosine similarity between two vectors."""
    if not a or not b or len(a) != len(b):
        return 0.0
    
    num = 0.0
    da = 0.0
    db = 0.0
    
    for x, y in zip(a, b):
        num += x * y
        da += x * x
        db += y * y
    
    if da == 0.0 or db == 0.0:
        return 0.0
    
    return num / math.sqrt(da * db)


def _keyword_score(text: str, query: str) -> float:
    """Calculate keyword overlap score between text and query."""
    if not text or not query:
        return 0.0
    
    # Extract significant words (length > 2)
    query_words = {w for w in query.lower().split() if len(w) > 2}
    text_words = set(text.lower().split())
    
    if not query_words:
        return 0.0
    
    overlap = len(query_words.intersection(text_words))
    return overlap / max(1.0, len(query_words))


def retrieve_top_k(
    *,
    report_id: int,
    query: str,
    k: int = None,
    sample_size: int = None,
    expand_neighbors: int = 0,
    max_results: Optional[int] = None,
) -> List[Dict]:
    """
    Retrieve top-k most relevant chunks for a query.
    
    Uses hybrid scoring: 0.7 * vector similarity + 0.3 * keyword overlap.
    
    Args:
        report_id: ID of the report to search
        query: Search query text
        k: Number of top results (default from settings)
        sample_size: Maximum candidates to consider
        expand_neighbors: Number of neighboring chunks to include
        max_results: Hard limit on results
        
    Returns:
        List of chunk dictionaries with scores and content
    """
    if k is None:
        k = getattr(settings, 'RAG_TOP_K', 6)
    if sample_size is None:
        sample_size = getattr(settings, 'RAG_SAMPLE_SIZE', 1000)
    
    # Get candidate chunks from this report
    candidates = list(
        ReportChunk.objects.filter(report_id=report_id).only(
            'id',
            'chunk_index',
            'chunk_text',
            'embedding',
            'page_number',
            'metadata',
        ).order_by('chunk_index')[:sample_size]
    )
    
    logger.info(f"🔍 Retrieving for report {report_id}: found {len(candidates)} candidate chunks")
    
    if not candidates:
        logger.warning(f"⚠️ No chunks found for report {report_id}")
        return []
    
    # Generate query embedding
    emb = EmbeddingService()
    qvec = emb.embed_single(query)
    
    # Score all candidates
    scored: List[Tuple[float, ReportChunk]] = []
    candidate_lookup: Dict[int, ReportChunk] = {}
    
    for c in candidates:
        candidate_lookup[c.chunk_index] = c
        
        # Get embedding (handle both list and JSON storage)
        vec = c.embedding if isinstance(c.embedding, list) else None
        
        # Calculate scores
        vscore = _cosine(vec or [], qvec) if vec else 0.0
        kscore = _keyword_score(c.chunk_text, query)
        
        # Hybrid score: vector + keyword
        if vec is None or len(vec) == 0:
            score = kscore
        else:
            score = (0.7 * vscore) + (0.3 * kscore)
        
        scored.append((score, c))
    
    # Sort by score descending
    scored.sort(key=lambda x: x[0], reverse=True)
    top = scored[:k]
    
    # Build results with optional neighbor expansion
    results: List[Dict] = []
    seen_ids: set = set()
    
    def _append_chunk(chunk: ReportChunk, score: float, role: str) -> None:
        if chunk.id in seen_ids:
            return
        seen_ids.add(chunk.id)
        results.append({
            'score': score,
            'chunk_id': chunk.id,
            'chunk_index': chunk.chunk_index,
            'text': chunk.chunk_text,
            'page_number': chunk.page_number,
            'metadata': chunk.metadata,
            'retrieval_role': role,
        })
    
    # Add top chunks
    for score, c in top:
        _append_chunk(c, score, role='primary')
    
    # Expand to neighbors if requested
    neighbor_radius = max(0, expand_neighbors)
    if neighbor_radius > 0 and top:
        if max_results is None:
            max_results = min(30, k + (neighbor_radius * 2 * min(k, 5)))
        
        for score, c in top:
            for offset in range(-neighbor_radius, neighbor_radius + 1):
                if offset == 0:
                    continue
                
                neighbor_index = c.chunk_index + offset
                neighbor = candidate_lookup.get(neighbor_index)
                
                if neighbor is None:
                    # Try to fetch from DB
                    neighbor = ReportChunk.objects.filter(
                        report_id=report_id,
                        chunk_index=neighbor_index
                    ).first()
                    if neighbor:
                        candidate_lookup[neighbor.chunk_index] = neighbor
                
                if neighbor:
                    neighbor_score = max(score - 0.001 * abs(offset), 0.0)
                    _append_chunk(neighbor, neighbor_score, role='neighbor')
                
                if max_results and len(results) >= max_results:
                    break
            
            if max_results and len(results) >= max_results:
                break
    
    # Apply final limit
    if max_results is None:
        max_results = k
    results = results[:max_results]
    
    # Log results
    if results:
        scores_preview = ", ".join(f"{r['score']:.3f}" for r in results[:3])
        logger.info(
            f"✅ Retrieved {len(results)} chunks (primary={len(top)}) "
            f"(scores: {scores_preview})"
        )
    
    return results


def retrieve_all_chunks(
    *,
    report_id: int,
    order_by: str = 'chunk_index',
) -> List[Dict]:
    """
    Retrieve ALL chunks from a report for comprehensive processing.
    
    Args:
        report_id: ID of the report
        order_by: How to order chunks ('chunk_index' or 'page_number')
        
    Returns:
        List of all chunks as dictionaries
    """
    if order_by == 'page_number':
        chunks_qs = ReportChunk.objects.filter(
            report_id=report_id
        ).order_by('page_number', 'chunk_index')
    else:
        chunks_qs = ReportChunk.objects.filter(
            report_id=report_id
        ).order_by('chunk_index')
    
    chunks = list(chunks_qs.only(
        'id',
        'chunk_index',
        'chunk_text',
        'page_number',
        'metadata',
    ))
    
    logger.info(f"📚 Retrieved ALL {len(chunks)} chunks for report {report_id}")
    
    if not chunks:
        logger.warning(f"⚠️ No chunks found for report {report_id}")
        return []
    
    # Convert to same format as retrieve_top_k
    results: List[Dict] = []
    for chunk in chunks:
        results.append({
            'score': 1.0,  # All chunks get equal score
            'chunk_id': chunk.id,
            'chunk_index': chunk.chunk_index,
            'text': chunk.chunk_text,
            'page_number': chunk.page_number,
            'metadata': chunk.metadata,
            'retrieval_role': 'comprehensive',
        })
    
    return results
