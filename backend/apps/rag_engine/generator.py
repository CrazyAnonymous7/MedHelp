"""
MedHelp RAG Generator
Generates answers using retrieved context and Gemini API.

Adapted from EDTREX NotebookLM with medical-safe prompts.
"""

from __future__ import annotations

from typing import Dict, List, Tuple

from django.conf import settings

from .gemini_client import GeminiClient, GeminiError


# Medical-safe system prompt
MEDICAL_SYSTEM_PROMPT = """You are a medical report analysis assistant for MedHelp. 
Your role is to help users understand their lung X-ray reports.

CRITICAL RULES:
1. You are NOT a doctor. You do NOT provide diagnoses.
2. Always use cautious, neutral language.
3. Present observations as "may indicate" or "could suggest", never as definitive conclusions.
4. Never claim certainty about medical conditions.
5. Always recommend consulting a qualified healthcare professional.
6. Cite sources from the provided context using [1], [2] notation.
7. If the context doesn't contain relevant information, say so clearly.
8. Focus on explaining medical terminology and helping users understand their reports.

DISCLAIMER: Your responses are for informational purposes only and do not constitute medical advice."""


def _format_context(chunks: List[Dict]) -> Tuple[str, List[Dict]]:
    """Format retrieved chunks into context block with citations."""
    lines: List[str] = []
    citations: List[Dict] = []
    
    for i, ch in enumerate(chunks, start=1):
        lines.append(f"[{i}] {ch.get('text', '').strip()}")
        citations.append({
            'index': i,
            'chunk_id': ch.get('chunk_id'),
            'chunk_index': ch.get('chunk_index'),
            'page_number': ch.get('page_number'),
            'retrieval_role': ch.get('retrieval_role', 'primary'),
        })
    
    return ("\n\n".join(lines), citations)


class RAGGenerator:
    """
    RAG-based answer generator using Gemini API.
    """
    
    def __init__(self) -> None:
        self._gemini = GeminiClient()
    
    def generate_answer(
        self,
        *,
        query: str,
        chunks: List[Dict],
        raise_on_error: bool = False
    ) -> Dict:
        """
        Generate an answer based on retrieved chunks.
        
        Args:
            query: User's question
            chunks: Retrieved context chunks
            raise_on_error: Whether to raise exceptions
            
        Returns:
            Dict with 'answer', 'citations', and 'disclaimer'
        """
        # Handle empty context
        if not chunks:
            return {
                'answer': (
                    "I don't have enough information from your report to answer that question. "
                    "Please ensure your report has been fully processed. If you just uploaded it, "
                    "please wait a moment and try again."
                ),
                'citations': [],
                'disclaimer': getattr(settings, 'MEDICAL_DISCLAIMER', ''),
            }
        
        context_block, citations = _format_context(chunks)
        
        prompt = f"""System Instructions:
{MEDICAL_SYSTEM_PROMPT}

Context from the medical report:
{context_block}

User Question: {query}

Provide a helpful, cautious response with inline citations [1], [2], etc.
Remember to recommend consulting a healthcare professional for medical decisions."""
        
        try:
            text = self._gemini.generate_content(
                prompt,
                stream=False,
                system_instruction=MEDICAL_SYSTEM_PROMPT
            )
            
        except GeminiError as e:
            if raise_on_error:
                raise
            
            error_code = getattr(e, 'error_code', 'UNKNOWN')
            
            if error_code in ['CONTENT_BLOCKED', 'SAFETY_BLOCK', 'NO_TEXT_CONTENT']:
                text = (
                    "I'm unable to generate a response due to content restrictions. "
                    "Please try rephrasing your question."
                )
            elif error_code == 'QUOTA_EXCEEDED':
                text = (
                    "The AI service is currently experiencing high demand. "
                    "Please try again in a few minutes."
                )
            else:
                text = (
                    "I encountered an issue generating a response. "
                    "Please try again or rephrase your question."
                )
                
        except Exception as e:
            if raise_on_error:
                raise
            text = (
                "I encountered an unexpected issue. "
                "Please try again or contact support if the problem persists."
            )
        
        return {
            'answer': text,
            'citations': citations,
            'disclaimer': getattr(settings, 'MEDICAL_DISCLAIMER', ''),
        }
    
    def generate_analysis(
        self,
        *,
        chunks: List[Dict],
        raise_on_error: bool = False
    ) -> Dict:
        """
        Generate a comprehensive analysis of the report.
        
        Args:
            chunks: All chunks from the report
            raise_on_error: Whether to raise exceptions
            
        Returns:
            Dict with 'summary', 'findings', 'concerns', 'recommendations'
        """
        if not chunks:
            return {
                'summary': 'Unable to analyze: No content extracted from report.',
                'findings': [],
                'concerns': [],
                'recommendations': ['Please ensure the report file is readable.'],
                'raw_response': {},
            }
        
        context_block, _ = _format_context(chunks)
        
        analysis_prompt = f"""System Instructions:
{MEDICAL_SYSTEM_PROMPT}

You are analyzing a lung X-ray report. Provide a structured analysis.

Report Content:
{context_block}

Provide your analysis in the following JSON format:
{{
    "summary": "A 2-3 sentence overview of the report's key points",
    "findings": [
        "Observation 1 from the report",
        "Observation 2 from the report"
    ],
    "concerns": [
        "Any areas that may warrant attention"
    ],
    "recommendations": [
        "Suggested next steps (always include consulting a doctor)"
    ]
}}

IMPORTANT:
- Use cautious language ("may indicate", "could suggest")
- Never provide definitive diagnoses
- Always recommend professional medical consultation
- Only report what is actually in the document
- Return ONLY valid JSON, no additional text"""
        
        try:
            response = self._gemini.generate_structured_content(
                prompt=analysis_prompt,
                schema={
                    'type': 'object',
                    'properties': {
                        'summary': {'type': 'string'},
                        'findings': {'type': 'array', 'items': {'type': 'string'}},
                        'concerns': {'type': 'array', 'items': {'type': 'string'}},
                        'recommendations': {'type': 'array', 'items': {'type': 'string'}},
                    },
                    'required': ['summary', 'findings'],
                },
                system_instruction=MEDICAL_SYSTEM_PROMPT
            )
            
            # Ensure recommendations always include doctor consultation
            recs = response.get('recommendations', [])
            if not any('doctor' in r.lower() or 'healthcare' in r.lower() for r in recs):
                recs.append('Consult a qualified healthcare professional for proper evaluation.')
                response['recommendations'] = recs
            
            response['raw_response'] = response.copy()
            return response
            
        except GeminiError as e:
            if raise_on_error:
                raise
            return {
                'summary': f'Analysis could not be completed: {str(e)}',
                'findings': [],
                'concerns': [],
                'recommendations': ['Please try again or contact support.'],
                'raw_response': {'error': str(e)},
            }
            
        except Exception as e:
            if raise_on_error:
                raise
            return {
                'summary': 'Analysis encountered an unexpected error.',
                'findings': [],
                'concerns': [],
                'recommendations': ['Please try again or contact support.'],
                'raw_response': {'error': str(e)},
            }
