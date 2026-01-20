"""
MedHelp Embedding Service
Generates vector embeddings for text chunks.

Adapted from EDTREX NotebookLM.
"""

from __future__ import annotations

from typing import Iterable, List

from django.conf import settings


class EmbeddingService:
    """
    Generates embeddings for text chunks.
    
    - If sentence-transformers is available, uses it (384-d by default model).
    - Otherwise, falls back to a deterministic hash-based pseudo-embedding
      (for development environments without ML dependencies).
    """

    def __init__(self, model_name: str = None) -> None:
        self._model = None
        self._dim = getattr(settings, 'EMBEDDING_DIMENSION', 384)
        
        if model_name is None:
            model_name = getattr(
                settings, 
                'EMBEDDING_MODEL', 
                'sentence-transformers/all-MiniLM-L6-v2'
            )
        
        try:
            from sentence_transformers import SentenceTransformer
            self._model = SentenceTransformer(model_name)
            # Probe to get actual dimensions
            try:
                probe = self._model.encode(["test"], convert_to_numpy=True)
                if probe is not None and len(probe.shape) == 2:
                    self._dim = int(probe.shape[1])
            except Exception:
                pass
        except Exception:
            self._model = None

    @property
    def dimensions(self) -> int:
        return self._dim

    def embed(self, texts: Iterable[str]) -> List[List[float]]:
        """
        Generate embeddings for a list of texts.
        
        Args:
            texts: Iterable of text strings
            
        Returns:
            List of embedding vectors (list of floats)
        """
        texts_list = list(texts)
        
        if not texts_list:
            return []
        
        if self._model is not None:
            try:
                import numpy as np
                vectors = self._model.encode(texts_list, convert_to_numpy=True)
                return vectors.tolist()
            except Exception:
                pass
        
        # Fallback: simple hashed embedding with fixed dim for development
        return [self._hash_to_vec(t, self._dim) for t in texts_list]

    def embed_single(self, text: str) -> List[float]:
        """
        Generate embedding for a single text.
        
        Args:
            text: Text string to embed
            
        Returns:
            Embedding vector (list of floats)
        """
        result = self.embed([text])
        return result[0] if result else []

    def _hash_to_vec(self, text: str, dim: int) -> List[float]:
        """
        Fallback: create a pseudo-embedding from text hash.
        
        This is deterministic and useful for development/testing
        without ML dependencies.
        """
        import hashlib
        
        digest = hashlib.sha256(text.encode('utf-8')).digest()
        # Repeat digest to fill dim
        vals = list(digest) * ((dim // len(digest)) + 1)
        vals = vals[:dim]
        # Normalize 0-255 to 0-1
        return [v / 255.0 for v in vals]
