"""
MedHelp AI Adapter Views
API endpoints for AI analysis and Q&A.
Extended to allow assigned doctors to access patient reports.
"""

import logging

from django.db.models import Q
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema, OpenApiParameter

from apps.core.exceptions import create_success_response
from apps.core.permissions import IsReportOwner
from apps.core.throttling import AIRateThrottle
from apps.reports.serializers import AIAnalysisSerializer, AIQuestionSerializer, AIQuestionCreateSerializer
from apps.reports.models import XRayReport

from .services import MedHelpAIService

logger = logging.getLogger(__name__)


def _get_report_for_user(report_id, user):
    """
    Get a report if the user is the owner OR the assigned doctor.
    Reusable access check for all AI endpoints.
    """
    try:
        return XRayReport.objects.get(
            Q(id=report_id) & (Q(user=user) | Q(referred_doctor=user))
        )
    except XRayReport.DoesNotExist:
        return None


@extend_schema(
    summary="Analyze a report",
    description="Generate AI analysis for an uploaded X-ray report.",
    tags=['AI'],
    responses={200: AIAnalysisSerializer}
)
class AnalyzeReportView(APIView):
    """
    AI Analysis endpoint.
    
    POST /api/ai/analyze/{report_id}
    
    Generates comprehensive AI analysis including:
    - Summary
    - Key findings
    - Areas of concern
    - Recommendations (with mandatory medical disclaimer)
    """
    
    permission_classes = [permissions.IsAuthenticated]
    throttle_classes = [AIRateThrottle]
    
    def post(self, request, report_id):
        # Verify ownership or assigned doctor
        report = _get_report_for_user(report_id, request.user)
        if not report:
            return Response({
                'success': False,
                'error_code': 'REPORT_NOT_FOUND',
                'message': 'Report not found.',
            }, status=status.HTTP_404_NOT_FOUND)
        
        # Check if already analyzed
        if hasattr(report, 'analysis') and report.analysis:
            return Response({
                'success': True,
                'message': 'Report already analyzed.',
                'data': AIAnalysisSerializer(report.analysis).data,
            })
        
        # Check processing status
        if report.ai_status != XRayReport.Status.COMPLETED:
            return Response({
                'success': False,
                'error_code': 'REPORT_PROCESSING',
                'message': 'Report is still being processed. Please try again shortly.',
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Generate analysis
        try:
            service = MedHelpAIService()
            analysis = service.analyze_report(report_id)
            
            logger.info(f"Analysis generated for report {report_id} by user {request.user.id}")
            
            return Response({
                'success': True,
                'message': 'Analysis completed successfully.',
                'data': AIAnalysisSerializer(analysis).data,
            })
            
        except Exception as e:
            error_message = str(e)
            error_code = 'ANALYSIS_FAILED'
            status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
            
            # Detect specific error types for better user feedback
            if 'QUOTA_EXCEEDED' in error_message or 'quota exceeded' in error_message.lower():
                error_code = 'QUOTA_EXCEEDED'
                error_message = 'AI service rate limit exceeded. Please wait a minute and try again.'
                status_code = status.HTTP_429_TOO_MANY_REQUESTS
            elif 'Resource exhausted' in error_message:
                error_code = 'RATE_LIMITED'
                error_message = 'Too many requests. Please wait 60 seconds and try again.'
                status_code = status.HTTP_429_TOO_MANY_REQUESTS
            elif 'SERVICE_UNAVAILABLE' in error_message:
                error_code = 'SERVICE_UNAVAILABLE'
                error_message = 'AI service is temporarily unavailable. Please try again in a few minutes.'
                status_code = status.HTTP_503_SERVICE_UNAVAILABLE
            elif 'PERMISSION_DENIED' in error_message or 'API key' in error_message.lower():
                error_code = 'API_ERROR'
                error_message = 'AI service configuration error. Please contact support.'
                status_code = status.HTTP_503_SERVICE_UNAVAILABLE
            
            logger.error(f"Analysis failed for report {report_id}: {e}")
            return Response({
                'success': False,
                'error_code': error_code,
                'message': error_message,
            }, status=status_code)


@extend_schema(
    summary="Ask a question about a report",
    description="Ask a question about an X-ray report using RAG-based Q&A.",
    tags=['AI'],
    request=AIQuestionCreateSerializer,
    responses={200: AIQuestionSerializer}
)
class AskQuestionView(APIView):
    """
    AI Q&A endpoint.
    
    POST /api/ai/ask/{report_id}
    
    Answers questions about a specific report using:
    - Vector similarity search
    - Contextual answer generation
    - Inline citations
    """
    
    permission_classes = [permissions.IsAuthenticated]
    throttle_classes = [AIRateThrottle]
    
    def post(self, request, report_id):
        # Verify ownership or assigned doctor
        report = _get_report_for_user(report_id, request.user)
        if not report:
            return Response({
                'success': False,
                'error_code': 'REPORT_NOT_FOUND',
                'message': 'Report not found.',
            }, status=status.HTTP_404_NOT_FOUND)
        
        # Validate input
        serializer = AIQuestionCreateSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({
                'success': False,
                'error_code': 'VALIDATION_ERROR',
                'message': 'Invalid question.',
                'details': serializer.errors,
            }, status=status.HTTP_400_BAD_REQUEST)
        
        question = serializer.validated_data['question']
        
        # Check processing status
        if report.ai_status != XRayReport.Status.COMPLETED:
            return Response({
                'success': False,
                'error_code': 'REPORT_PROCESSING',
                'message': 'Report is still being processed. Please try again shortly.',
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Generate answer — pass report.user as ownership context for the service
        try:
            service = MedHelpAIService()
            ai_question = service.ask_question(
                report_id=report_id,
                question=question,
                user=None  # Skip ownership check in service since we already checked
            )
            
            logger.info(f"Question answered for report {report_id} by user {request.user.id}")
            
            return Response({
                'success': True,
                'data': AIQuestionSerializer(ai_question).data,
            })
            
        except Exception as e:
            logger.error(f"Q&A failed for report {report_id}: {e}")
            return Response({
                'success': False,
                'error_code': 'AI_SERVICE_ERROR',
                'message': f'Could not generate answer: {str(e)}',
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@extend_schema(
    summary="Get analysis for a report",
    description="Retrieve existing AI analysis for a report.",
    tags=['AI'],
    responses={200: AIAnalysisSerializer}
)
class GetAnalysisView(APIView):
    """
    Get existing analysis endpoint.
    
    GET /api/ai/analysis/{report_id}
    """
    
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request, report_id):
        # Verify access
        report = _get_report_for_user(report_id, request.user)
        if not report:
            return Response({
                'success': False,
                'error_code': 'NOT_FOUND',
                'message': 'Report not found.',
            }, status=status.HTTP_404_NOT_FOUND)
        
        try:
            service = MedHelpAIService()
            # Get analysis without ownership check (already done above)
            analysis = service.get_analysis(report_id, user=None)
            
            if not analysis:
                return Response({
                    'success': False,
                    'error_code': 'NOT_FOUND',
                    'message': 'No analysis available for this report.',
                }, status=status.HTTP_404_NOT_FOUND)
            
            return create_success_response(AIAnalysisSerializer(analysis).data)
            
        except Exception as e:
            return Response({
                'success': False,
                'error_code': 'ERROR',
                'message': str(e),
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@extend_schema(
    summary="Get questions for a report",
    description="Retrieve all Q&A history for a report.",
    tags=['AI'],
    responses={200: AIQuestionSerializer(many=True)}
)
class GetQuestionsView(APIView):
    """
    Get questions history endpoint.
    
    GET /api/ai/questions/{report_id}
    """
    
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request, report_id):
        # Verify access
        report = _get_report_for_user(report_id, request.user)
        if not report:
            return Response({
                'success': False,
                'error_code': 'NOT_FOUND',
                'message': 'Report not found.',
            }, status=status.HTTP_404_NOT_FOUND)
        
        try:
            service = MedHelpAIService()
            questions = service.get_questions(report_id, user=None)
            
            return Response({
                'success': True,
                'data': AIQuestionSerializer(questions, many=True).data,
            })
            
        except Exception as e:
            return Response({
                'success': False,
                'error_code': 'ERROR',
                'message': str(e),
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
