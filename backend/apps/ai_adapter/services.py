"""
MedHelp AI Adapter Services
Bridge between API endpoints and RAG engine.
"""

import logging
from typing import Dict, Optional

from django.conf import settings
from django.utils import timezone

from apps.core.exceptions import AIServiceError, AnalysisFailedError, ReportNotFoundError
from apps.reports.models import AIAnalysis, AIQuestion, ReportChunk, XRayReport
from apps.rag_engine.generator import RAGGenerator
from apps.rag_engine.retrieval import retrieve_top_k, retrieve_all_chunks

from .prompts import get_disclaimer
from .validators import validate_analysis_output, validate_question_input

logger = logging.getLogger(__name__)


class MedHelpAIService:
    """
    Main AI service for MedHelp.
    
    Provides:
    - Report analysis
    - Q&A functionality
    - Safety and validation
    """
    
    def __init__(self):
        self._generator = RAGGenerator()
    
    def analyze_report(self, report_id: int) -> AIAnalysis:
        """
        Generate AI analysis for a report.
        
        Uses Gemini Vision for image files (JPEG/PNG) and text-based
        analysis for PDFs with extracted text.
        
        Args:
            report_id: ID of the report to analyze
            
        Returns:
            AIAnalysis instance
        """
        # Get report
        try:
            report = XRayReport.objects.get(id=report_id)
        except XRayReport.DoesNotExist:
            raise ReportNotFoundError()
        
        # Check if already analyzed
        if hasattr(report, 'analysis') and report.analysis:
            logger.info(f"Report {report_id} already analyzed, returning existing")
            return report.analysis
        
        # Check if report is processed
        if report.ai_status != XRayReport.Status.COMPLETED:
            raise AnalysisFailedError(
                "Report has not been fully processed. Please wait for processing to complete."
            )
        
        # Determine analysis method based on file type
        is_image = report.file_type == XRayReport.FileType.IMAGE
        
        if is_image and report.file:
            # Use Gemini Vision for direct image analysis
            logger.info(f"Using vision analysis for image report {report_id}")
            result = self._analyze_image(report)
        else:
            # Use text-based RAG analysis
            logger.info(f"Using text analysis for report {report_id}")
            result = self._analyze_text(report)
        
        # Validate output
        result = validate_analysis_output(result)
        
        # Create AIAnalysis record
        analysis = AIAnalysis.objects.create(
            report=report,
            summary=result.get('summary', 'Analysis could not be completed.'),
            findings=result.get('findings', []),
            concerns=result.get('concerns', []),
            recommendations=result.get('recommendations', []),
            disclaimer=get_disclaimer(),
            raw_response=result.get('raw_response', {}),
            confidence_score=self._calculate_confidence(result),
        )
        
        # Update user stats
        if hasattr(report.user, 'profile'):
            report.user.profile.increment_analyses()
        
        logger.info(f"Created analysis {analysis.id} for report {report_id}")
        
        return analysis
    
    def _analyze_image(self, report: XRayReport) -> Dict:
        """Analyze image using Gemini Vision."""
        from apps.rag_engine.gemini_client import GeminiClient
        
        client = GeminiClient()
        
        prompt = """You are an expert radiologist assistant. Analyze this lung X-ray image comprehensively.

PRIORITY ASSESSMENT AREAS:
1. LUNG CANCER INDICATORS:
   - Pulmonary nodules (especially >1cm, irregular borders, spiculated margins)
   - Lung masses (solid lesions >3cm)
   - Hilar enlargement or lymphadenopathy
   - Pleural effusion (may indicate metastatic disease)
   - Mediastinal widening

2. OTHER LUNG CONDITIONS:
   - Pneumonia (consolidations, air bronchograms)
   - COPD/Emphysema (hyperinflation, flattened diaphragms, bullae)
   - Pulmonary edema (bat-wing pattern, Kerley B lines)
   - Tuberculosis (upper lobe involvement, cavitations)
   - Pneumothorax (absent lung markings, visible pleural line)

3. CARDIAC ASSESSMENT:
   - Heart size (cardiomegaly if CTR >50%)
   - Cardiac silhouette shape
   - Signs of heart failure

4. OVERALL LUNG HEALTH:
   - Lung field clarity
   - Vascular markings
   - Costophrenic angles

Provide your analysis in JSON format:
{
    "summary": "Overall assessment including lung health status and any concerning findings",
    "findings": ["Finding 1 with specific details", "Finding 2", ...],
    "concerns": ["Concern requiring follow-up", ...],
    "recommendations": ["Specific recommendation 1", "Recommendation 2", ...]
}

BE SPECIFIC about locations (right/left lung, upper/middle/lower zone) and characteristics."""
        
        system_instruction = """You are a medical imaging AI assistant specializing in lung X-ray interpretation.
Your primary focus is detecting signs of lung disease, particularly:
- Early indicators of lung cancer
- Pneumonia and infections
- Chronic conditions like COPD
- Cardiac-related pulmonary issues

Always be clear that this is an AI-assisted analysis. Patients MUST consult with their healthcare provider for definitive diagnosis.
Be thorough, specific, and use appropriate medical terminology while remaining accessible."""
        
        try:
            response = client.generate_vision_content(
                image_path=report.file.path,
                prompt=prompt,
                system_instruction=system_instruction
            )
            
            # Parse JSON from response
            import json
            import re
            
            try:
                return json.loads(response)
            except json.JSONDecodeError:
                # Extract JSON if wrapped in markdown
                match = re.search(r'\{[\s\S]*\}', response)
                if match:
                    return json.loads(match.group())
                
                # Return raw response as summary
                return {
                    'summary': response,
                    'findings': ['See summary above'],
                    'concerns': [],
                    'recommendations': ['Consult with your healthcare provider for interpretation.'],
                    'raw_response': {'text': response}
                }
                
        except Exception as e:
            logger.error(f"Vision analysis failed: {e}")
            raise AIServiceError(f"Image analysis failed: {str(e)}")
    
    def _analyze_text(self, report: XRayReport) -> Dict:
        """Analyze report using text-based RAG."""
        chunks = retrieve_all_chunks(report_id=report.id)
        
        if not chunks:
            raise AnalysisFailedError(
                "No content extracted from report. Please ensure the file is readable."
            )
        
        logger.info(f"Analyzing report {report.id} with {len(chunks)} chunks")
        
        try:
            return self._generator.generate_analysis(chunks=chunks)
        except Exception as e:
            logger.error(f"Text analysis failed for report {report.id}: {e}")
            raise AIServiceError(f"Analysis generation failed: {str(e)}")
    
    def ask_question(
        self,
        report_id: int,
        question: str,
        user=None
    ) -> AIQuestion:
        """
        Answer a question about a report using RAG.
        
        Args:
            report_id: ID of the report
            question: User's question
            user: User asking (for ownership validation)
            
        Returns:
            AIQuestion instance
        """
        # Get report (with ownership check if user provided)
        try:
            if user:
                report = XRayReport.objects.get(id=report_id, user=user)
            else:
                report = XRayReport.objects.get(id=report_id)
        except XRayReport.DoesNotExist:
            raise ReportNotFoundError()
        
        # Validate question
        question = validate_question_input(question)
        
        # Check report status
        if report.ai_status != XRayReport.Status.COMPLETED:
            raise AnalysisFailedError(
                "Report is still being processed. Please try again shortly."
            )
        
        logger.info(f"Answering question for report {report_id}: {question[:50]}...")
        
        # For image reports, use vision-based Q&A with analysis context
        is_image = report.file_type == XRayReport.FileType.IMAGE
        
        if is_image and report.file:
            result = self._answer_with_vision(report, question)
        else:
            # Use RAG for PDFs
            chunks = retrieve_top_k(
                report_id=report_id,
                query=question,
                k=getattr(settings, 'RAG_TOP_K', 6),
                expand_neighbors=getattr(settings, 'RAG_NEIGHBOR_EXPANSION', 1),
            )
            
            try:
                result = self._generator.generate_answer(
                    query=question,
                    chunks=chunks,
                )
            except Exception as e:
                logger.error(f"Answer generation failed for report {report_id}: {e}")
                raise AIServiceError(f"Could not generate answer: {str(e)}")
        
        # Create AIQuestion record
        ai_question = AIQuestion.objects.create(
            report=report,
            question_text=question,
            ai_answer=result.get('answer', 'I was unable to answer your question.'),
            citations=result.get('citations', []),
            is_answered=True,
            answered_at=timezone.now(),
        )
        
        # Update user stats
        if hasattr(report.user, 'profile'):
            report.user.profile.increment_questions()
        
        logger.info(f"Created answer {ai_question.id} for report {report_id}")
        
        return ai_question
    
    def _answer_with_vision(self, report: XRayReport, question: str) -> Dict:
        """Answer a question using Gemini Vision on the X-ray image."""
        from apps.rag_engine.gemini_client import GeminiClient
        
        client = GeminiClient()
        
        # Get existing analysis if available for context
        analysis_context = ""
        if hasattr(report, 'analysis') and report.analysis:
            analysis = report.analysis
            analysis_context = f"""
Previous AI Analysis of this X-ray:
- Summary: {analysis.summary}
- Key Findings: {', '.join(analysis.findings or [])}
- Concerns: {', '.join(analysis.concerns or [])}
"""
        
        prompt = f"""You are an expert radiologist assistant analyzing a lung X-ray image.

{analysis_context}

USER QUESTION: {question}

Based on the X-ray image provided and the analysis context above, please answer the user's question thoroughly.

FOCUS AREAS for lung X-ray analysis:
- Lung fields clarity and any opacities/nodules
- Signs of lung cancer (masses, nodules > 3cm, irregular borders)
- Pneumonia indicators (consolidations, infiltrates)
- Heart size and cardiac silhouette
- Pleural effusions or pneumothorax
- COPD signs (hyperinflation, flattened diaphragms)

Provide a detailed, helpful answer that directly addresses the question.
If discussing potential serious conditions like cancer, always recommend professional medical consultation.

IMPORTANT: This is a medical AI assistant. Always remind the patient to consult with their healthcare provider for definitive diagnosis."""
        
        system_instruction = """You are a medical imaging AI assistant helping patients understand their lung X-ray images.
Focus on providing clear, accurate, and helpful responses about the X-ray findings.
Be thorough but accessible. Always recommend professional medical consultation for serious concerns."""
        
        try:
            response = client.generate_vision_content(
                image_path=report.file.path,
                prompt=prompt,
                system_instruction=system_instruction
            )
            
            return {
                'answer': response,
                'citations': [{'source': 'X-ray Image Analysis', 'type': 'vision'}]
            }
            
        except Exception as e:
            logger.error(f"Vision Q&A failed: {e}")
            raise AIServiceError(f"Could not answer question: {str(e)}")
    
    def get_analysis(self, report_id: int, user=None) -> Optional[AIAnalysis]:
        """
        Get existing analysis for a report.
        
        Args:
            report_id: ID of the report
            user: Optional user for ownership check
            
        Returns:
            AIAnalysis or None
        """
        try:
            if user:
                report = XRayReport.objects.select_related('analysis').get(
                    id=report_id, user=user
                )
            else:
                report = XRayReport.objects.select_related('analysis').get(
                    id=report_id
                )
            
            return getattr(report, 'analysis', None)
            
        except XRayReport.DoesNotExist:
            raise ReportNotFoundError()
    
    def get_questions(self, report_id: int, user=None) -> list:
        """
        Get all questions for a report.
        
        Args:
            report_id: ID of the report
            user: Optional user for ownership check
            
        Returns:
            List of AIQuestion instances
        """
        try:
            if user:
                report = XRayReport.objects.get(id=report_id, user=user)
            else:
                report = XRayReport.objects.get(id=report_id)
            
            return list(report.questions.order_by('-created_at'))
            
        except XRayReport.DoesNotExist:
            raise ReportNotFoundError()
    
    def _calculate_confidence(self, result: Dict) -> float:
        """Calculate confidence score for analysis."""
        score = 0.5  # Base score
        
        # Higher confidence if summary is substantial
        if result.get('summary') and len(result['summary']) > 50:
            score += 0.2
        
        # Higher if findings are present
        if result.get('findings') and len(result['findings']) > 0:
            score += 0.15
        
        # Ensure recommendations present
        if result.get('recommendations') and len(result['recommendations']) > 0:
            score += 0.15
        
        return min(1.0, score)
