"""
MedHelp RAG Engine Tests
"""

import pytest

from apps.rag_engine.embeddings import EmbeddingService
from apps.rag_engine.chunking import recursive_split, estimate_chunk_count
from apps.rag_engine.retrieval import retrieve_top_k
from apps.ai_adapter.validators import (
    validate_question_input,
    validate_analysis_output,
    soften_diagnostic_language,
)


class TestEmbeddingService:
    """Tests for embedding service."""
    
    def test_embed_single_text(self):
        """Test embedding a single text."""
        service = EmbeddingService()
        result = service.embed(['Hello world'])
        
        assert len(result) == 1
        assert len(result[0]) == service.dimensions
    
    def test_embed_multiple_texts(self):
        """Test embedding multiple texts."""
        service = EmbeddingService()
        texts = ['First text', 'Second text', 'Third text']
        result = service.embed(texts)
        
        assert len(result) == 3
        assert all(len(v) == service.dimensions for v in result)
    
    def test_embed_empty_list(self):
        """Test embedding empty list."""
        service = EmbeddingService()
        result = service.embed([])
        
        assert result == []
    
    def test_embed_single_method(self):
        """Test embed_single convenience method."""
        service = EmbeddingService()
        result = service.embed_single('Test text')
        
        assert len(result) == service.dimensions


class TestChunking:
    """Tests for text chunking."""
    
    def test_recursive_split_basic(self):
        """Test basic text splitting."""
        text = "This is a test. " * 100
        chunks = recursive_split(text, chunk_size=100, chunk_overlap=20)
        
        assert len(chunks) > 1
        assert all(len(c) <= 100 for c in chunks)
    
    def test_recursive_split_empty(self):
        """Test splitting empty text."""
        chunks = recursive_split("", chunk_size=100)
        
        assert chunks == []
    
    def test_recursive_split_short(self):
        """Test splitting text shorter than chunk size."""
        text = "Short text."
        chunks = recursive_split(text, chunk_size=100)
        
        assert len(chunks) == 1
        assert chunks[0] == "Short text."
    
    def test_estimate_chunk_count(self):
        """Test chunk count estimation."""
        text = "A" * 5000
        estimate = estimate_chunk_count(text, chunk_size=1000)
        
        assert estimate >= 5


@pytest.mark.django_db
class TestRetrieval:
    """Tests for vector retrieval."""
    
    def test_retrieve_top_k_basic(
        self,
        sample_report_with_chunks,
        mock_embeddings
    ):
        """Test basic retrieval."""
        report, chunks = sample_report_with_chunks
        
        results = retrieve_top_k(
            report_id=report.id,
            query='X-ray results',
            k=2
        )
        
        assert len(results) <= 2
        assert all('text' in r for r in results)
    
    def test_retrieve_top_k_empty_report(self, sample_report, mock_embeddings):
        """Test retrieval from report with no chunks."""
        results = retrieve_top_k(
            report_id=sample_report.id,
            query='test query',
            k=5
        )
        
        assert results == []


class TestValidators:
    """Tests for input/output validators."""
    
    def test_validate_question_input_valid(self):
        """Test valid question input."""
        result = validate_question_input("What does the report show?")
        
        assert result == "What does the report show?"
    
    def test_validate_question_input_empty(self):
        """Test empty question raises error."""
        with pytest.raises(ValueError):
            validate_question_input("")
    
    def test_validate_question_input_too_short(self):
        """Test too short question raises error."""
        with pytest.raises(ValueError):
            validate_question_input("Hi")
    
    def test_validate_analysis_output_complete(self):
        """Test validating complete analysis output."""
        result = validate_analysis_output({
            'summary': 'Test summary',
            'findings': ['Finding 1'],
            'concerns': ['Concern 1'],
            'recommendations': ['See a doctor'],
        })
        
        assert 'summary' in result
        assert 'recommendations' in result
    
    def test_validate_analysis_output_missing_fields(self):
        """Test validating incomplete analysis output."""
        result = validate_analysis_output({
            'summary': 'Test summary',
        })
        
        assert 'findings' in result
        assert 'concerns' in result
        assert 'recommendations' in result
        # Should add medical consultation recommendation
        assert any('healthcare' in r.lower() or 'doctor' in r.lower() 
                   for r in result['recommendations'])
    
    def test_soften_diagnostic_language(self):
        """Test softening diagnostic language."""
        result = soften_diagnostic_language({
            'summary': 'The diagnosis shows pneumonia.',
            'findings': ['Patient definitely has condition X.'],
            'concerns': [],
            'recommendations': [],
        })
        
        assert 'diagnosis' not in result['summary'].lower()
        assert 'definitely' not in result['findings'][0].lower()


class TestDisclaimerEnforcement:
    """Tests for disclaimer enforcement."""
    
    def test_analysis_output_includes_medical_recommendation(self):
        """Test that all analyses include medical consultation recommendation."""
        result = validate_analysis_output({
            'summary': 'Test summary',
            'findings': ['Finding 1'],
            'concerns': [],
            'recommendations': ['Rest well'],  # No medical recommendation
        })
        
        # Should have added medical consultation
        has_medical = any(
            'healthcare' in r.lower() or 'doctor' in r.lower() or 'physician' in r.lower()
            for r in result['recommendations']
        )
        assert has_medical
