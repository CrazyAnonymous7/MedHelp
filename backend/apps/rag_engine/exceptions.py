"""
MedHelp RAG Engine Exceptions
Custom exceptions for RAG operations.

Adapted from EDTREX NotebookLM.
"""

from __future__ import annotations

from typing import Any, Dict


class RAGException(Exception):
    """Base exception for RAG operations."""
    
    def __init__(
        self,
        code: str,
        message: str,
        *,
        detail: str | None = None,
        diagnostics: Dict[str, Any] | None = None,
    ) -> None:
        super().__init__(detail or message)
        self.code = code
        self.message = message
        self.detail = detail or message
        self.diagnostics = diagnostics or {}
    
    def as_dict(self) -> Dict[str, Any]:
        return {
            'code': self.code,
            'message': self.message,
            'detail': self.detail,
            'diagnostics': self.diagnostics,
        }


class EmbeddingError(RAGException):
    """Error during embedding generation."""
    pass


class RetrievalError(RAGException):
    """Error during chunk retrieval."""
    pass


class GenerationError(RAGException):
    """Error during answer generation."""
    pass


class ParsingError(RAGException):
    """Error during document parsing."""
    pass


class ChunkingError(RAGException):
    """Error during text chunking."""
    pass


class ContextTooLargeError(RAGException):
    """Error when context exceeds model limits."""
    
    def __init__(
        self,
        message: str = "Context too large for model",
        *,
        token_count: int = 0,
        max_tokens: int = 0,
    ):
        super().__init__(
            code='CONTEXT_TOO_LARGE',
            message=message,
            diagnostics={
                'token_count': token_count,
                'max_tokens': max_tokens,
            }
        )
