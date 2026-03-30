"""
MedHelp Report Views
API endpoints for X-ray report management.
Extended with doctor case access, feedback, and referral.
"""

import logging

from django.db.models import Q
from django.http import FileResponse
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.parsers import MultiPartParser, FormParser
from drf_spectacular.utils import extend_schema, extend_schema_view, OpenApiParameter

from apps.core.exceptions import (
    ReportNotFoundError,
    InvalidReportError,
    create_success_response,
)
from apps.core.permissions import (
    IsReportOwner,
    IsReportOwnerOrAssignedDoctor,
    IsDoctor,
    ReportOwnershipMixin,
)
from apps.core.throttling import UploadRateThrottle, ReportDownloadThrottle

from .models import XRayReport, DoctorFeedback
from .serializers import (
    ReportUploadSerializer,
    ReportListSerializer,
    ReportDetailSerializer,
    ReportDownloadSerializer,
    DoctorFeedbackSerializer,
    DoctorFeedbackCreateSerializer,
    ReferReportSerializer,
)
from .services import ReportProcessingService
from .pdf_generator import MedicalReportGenerator

logger = logging.getLogger(__name__)


# =============================================================================
# REPORT VIEWS
# =============================================================================

@extend_schema_view(
    post=extend_schema(
        summary="Upload X-ray report",
        description="Upload a lung X-ray report (PDF or image) for AI analysis.",
        tags=['Reports'],
        responses={201: ReportDetailSerializer}
    )
)
class ReportUploadView(generics.CreateAPIView):
    """
    Upload X-ray report endpoint.
    
    POST /api/reports/upload
    
    Accepts PDF or image files containing lung X-ray reports.
    Triggers async processing for text extraction and chunking.
    """
    
    serializer_class = ReportUploadSerializer
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]
    throttle_classes = [UploadRateThrottle]
    
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        report = serializer.save()
        
        # Process report (sync in dev, async in prod)
        from django.conf import settings
        service = ReportProcessingService()
        
        if getattr(settings, 'CELERY_TASK_ALWAYS_EAGER', False):
            # Development: process synchronously
            try:
                service.process_report(report)
            except Exception as e:
                logger.error(f"Report processing failed: {e}")
                # Don't fail the upload
        else:
            # Production: queue for async processing
            try:
                service.process_report_async(report.id)
            except Exception as e:
                logger.error(f"Failed to queue report processing: {e}")
        
        # Refresh report to get updated status
        report.refresh_from_db()
        
        # Update user profile stats
        if hasattr(request.user, 'profile'):
            request.user.profile.increment_reports()
        
        logger.info(f"Report uploaded: {report.id} by user {request.user.id}")
        
        return Response(
            {
                'success': True,
                'message': 'Report uploaded and processed successfully.' if report.is_processed else 'Report uploaded. Processing started.',
                'data': ReportDetailSerializer(report).data,
            },
            status=status.HTTP_201_CREATED
        )


@extend_schema_view(
    get=extend_schema(
        summary="List user's reports",
        description="Get a paginated list of the user's X-ray reports.",
        tags=['Reports'],
        responses={200: ReportListSerializer(many=True)}
    )
)
class ReportListView(ReportOwnershipMixin, generics.ListAPIView):
    """
    List user's reports endpoint.
    
    GET /api/reports/
    
    Returns paginated list of user's reports with summary information.
    """
    
    serializer_class = ReportListSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = XRayReport.objects.all()
    
    def get_queryset(self):
        """Filter to user's reports only."""
        return XRayReport.objects.filter(
            user=self.request.user
        ).select_related('analysis', 'referred_doctor').prefetch_related('questions', 'doctor_feedbacks')
    
    def list(self, request, *args, **kwargs):
        response = super().list(request, *args, **kwargs)
        return Response({
            'success': True,
            'data': response.data,
        })


@extend_schema_view(
    get=extend_schema(
        summary="Get report details",
        description="Get detailed information about a specific report including analysis.",
        tags=['Reports'],
        responses={200: ReportDetailSerializer}
    )
)
class ReportDetailView(generics.RetrieveAPIView):
    """
    Report detail endpoint.
    
    GET /api/reports/{id}
    
    Returns full report details including analysis and questions.
    Accessible by report owner (patient) or assigned doctor.
    """
    
    serializer_class = ReportDetailSerializer
    permission_classes = [permissions.IsAuthenticated, IsReportOwnerOrAssignedDoctor]
    queryset = XRayReport.objects.all()
    lookup_field = 'id'
    
    def get_queryset(self):
        """Allow both owner and assigned doctor to access."""
        user = self.request.user
        return XRayReport.objects.filter(
            Q(user=user) | Q(referred_doctor=user)
        ).select_related('analysis', 'referred_doctor').prefetch_related('questions', 'doctor_feedbacks')
    
    def retrieve(self, request, *args, **kwargs):
        try:
            instance = self.get_object()
        except XRayReport.DoesNotExist:
            raise ReportNotFoundError()
        
        serializer = self.get_serializer(instance)
        return create_success_response(serializer.data)


@extend_schema(
    summary="Download report as PDF",
    description="Generate and download a professional medical report PDF.",
    tags=['Reports'],
    parameters=[
        OpenApiParameter(
            name='format',
            type=str,
            location=OpenApiParameter.QUERY,
            description='Output format (pdf or docx)',
            default='pdf'
        )
    ]
)
class ReportDownloadView(APIView):
    """
    Report download endpoint.
    
    GET /api/reports/{id}/download
    
    Generates a professional medical report with:
    - Patient information
    - AI findings summary
    - Concerns highlighted
    - Mandatory disclaimer
    """
    
    permission_classes = [permissions.IsAuthenticated, IsReportOwnerOrAssignedDoctor]
    throttle_classes = [ReportDownloadThrottle]
    
    def get(self, request, id):
        # Get report - allow owner or assigned doctor
        try:
            report = XRayReport.objects.select_related(
                'analysis', 'user'
            ).prefetch_related(
                'doctor_feedbacks__doctor'
            ).get(Q(id=id) & (Q(user=request.user) | Q(referred_doctor=request.user)))
        except XRayReport.DoesNotExist:
            raise ReportNotFoundError()
        
        # Check if analysis exists
        if not report.has_analysis:
            raise InvalidReportError(
                "Report has not been analyzed yet. Please wait for analysis to complete."
            )
        
        # Get format from query params
        output_format = request.query_params.get('format', 'pdf')
        
        # Generate report
        try:
            generator = MedicalReportGenerator()
            
            if output_format == 'pdf':
                pdf_buffer = generator.generate_pdf(report)
                filename = f"medical_report_{report.id}.pdf"
                content_type = 'application/pdf'
                
                response = FileResponse(
                    pdf_buffer,
                    content_type=content_type,
                    as_attachment=True,
                    filename=filename
                )
            else:
                # Default to PDF for now
                pdf_buffer = generator.generate_pdf(report)
                filename = f"medical_report_{report.id}.pdf"
                
                response = FileResponse(
                    pdf_buffer,
                    content_type='application/pdf',
                    as_attachment=True,
                    filename=filename
                )
            
            logger.info(f"Report downloaded: {report.id} by user {request.user.id}")
            return response
            
        except Exception as e:
            logger.error(f"Failed to generate report PDF: {e}")
            raise InvalidReportError("Failed to generate report. Please try again.")


@extend_schema(
    summary="Delete a report",
    description="Permanently delete a report and all associated data.",
    tags=['Reports'],
)
class ReportDeleteView(generics.DestroyAPIView):
    """
    Report delete endpoint.
    
    DELETE /api/reports/{id}
    
    Permanently deletes the report and all associated:
    - AI Analysis
    - Questions/Answers
    - Chunks and embeddings
    - Uploaded file
    """
    
    permission_classes = [permissions.IsAuthenticated, IsReportOwner]
    queryset = XRayReport.objects.all()
    lookup_field = 'id'
    
    def get_queryset(self):
        return XRayReport.objects.filter(user=self.request.user)
    
    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        report_id = instance.id
        self.perform_destroy(instance)
        
        logger.info(f"Report deleted: {report_id} by user {request.user.id}")
        
        return Response({
            'success': True,
            'message': 'Report deleted successfully.',
        }, status=status.HTTP_200_OK)


@extend_schema(
    summary="Get report processing status",
    description="Check the current processing status of a report.",
    tags=['Reports'],
)
class ReportStatusView(APIView):
    """
    Report status endpoint.
    
    GET /api/reports/{id}/status
    
    Returns current processing status and any errors.
    """
    
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request, id):
        try:
            report = XRayReport.objects.get(
                Q(id=id) & (Q(user=request.user) | Q(referred_doctor=request.user))
            )
        except XRayReport.DoesNotExist:
            raise ReportNotFoundError()
        
        return create_success_response({
            'id': report.id,
            'status': report.ai_status,
            'is_processed': report.is_processed,
            'has_analysis': report.has_analysis,
            'error': report.processing_error if report.ai_status == 'failed' else None,
        })


# =============================================================================
# DOCTOR-SPECIFIC VIEWS
# =============================================================================

@extend_schema(
    summary="List doctor's assigned cases",
    description="Get all reports assigned/referred to this doctor.",
    tags=['Doctor'],
    responses={200: ReportListSerializer(many=True)}
)
class DoctorCaseListView(generics.ListAPIView):
    """
    Doctor's assigned cases endpoint.
    
    GET /api/reports/doctor/cases/
    """
    
    serializer_class = ReportListSerializer
    permission_classes = [permissions.IsAuthenticated, IsDoctor]
    
    def get_queryset(self):
        return XRayReport.objects.filter(
            referred_doctor=self.request.user
        ).select_related('analysis', 'user', 'referred_doctor').prefetch_related('questions', 'doctor_feedbacks')
    
    def list(self, request, *args, **kwargs):
        response = super().list(request, *args, **kwargs)
        return Response({
            'success': True,
            'data': response.data,
        })


@extend_schema(
    summary="Get feedback for a report",
    description="Retrieve all doctor feedback for a specific report.",
    tags=['Doctor'],
    responses={200: DoctorFeedbackSerializer(many=True)}
)
class ReportFeedbackListView(APIView):
    """
    GET /api/reports/{id}/feedback/
    
    Accessible by report owner (patient) or assigned doctor.
    """
    
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request, id):
        try:
            report = XRayReport.objects.get(
                Q(id=id) & (Q(user=request.user) | Q(referred_doctor=request.user))
            )
        except XRayReport.DoesNotExist:
            raise ReportNotFoundError()
        
        feedbacks = DoctorFeedback.objects.filter(report=report).select_related('doctor')
        return create_success_response(
            DoctorFeedbackSerializer(feedbacks, many=True).data
        )


@extend_schema(
    summary="Create or update doctor feedback",
    description="Doctor writes or updates feedback for an assigned report.",
    tags=['Doctor'],
    request=DoctorFeedbackCreateSerializer,
    responses={200: DoctorFeedbackSerializer}
)
class DoctorFeedbackCreateView(APIView):
    """
    POST /api/reports/{id}/feedback/create/
    
    Creates or updates doctor feedback for an assigned report.
    One feedback per doctor per report.
    """
    
    permission_classes = [permissions.IsAuthenticated, IsDoctor]
    
    def post(self, request, id):
        # Verify doctor is assigned to this report
        try:
            report = XRayReport.objects.get(id=id, referred_doctor=request.user)
        except XRayReport.DoesNotExist:
            return Response({
                'success': False,
                'error_code': 'NOT_FOUND',
                'message': 'Report not found or you are not assigned to it.',
            }, status=status.HTTP_404_NOT_FOUND)
        
        serializer = DoctorFeedbackCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        # Upsert: create or update feedback
        feedback, created = DoctorFeedback.objects.update_or_create(
            report=report,
            doctor=request.user,
            defaults={'feedback_text': serializer.validated_data['feedback_text']}
        )
        
        logger.info(f"Doctor {request.user.id} {'created' if created else 'updated'} feedback for report {id}")
        
        return create_success_response(
            DoctorFeedbackSerializer(feedback).data,
            message='Feedback saved successfully.'
        )


@extend_schema(
    summary="Refer report to a doctor",
    description="Patient refers their report to a doctor by email.",
    tags=['Reports'],
    request=ReferReportSerializer,
)
class ReferToDoctorView(APIView):
    """
    POST /api/reports/{id}/refer/
    
    Patient refers their report to a doctor.
    """
    
    permission_classes = [permissions.IsAuthenticated]
    
    def post(self, request, id):
        # Get report owned by patient
        try:
            report = XRayReport.objects.get(id=id, user=request.user)
        except XRayReport.DoesNotExist:
            raise ReportNotFoundError()
        
        serializer = ReferReportSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        
        doctor = serializer.context['doctor']
        report.referred_doctor = doctor
        report.save(update_fields=['referred_doctor', 'updated_at'])
        
        logger.info(f"Report {id} referred to doctor {doctor.id} by patient {request.user.id}")
        
        return create_success_response(
            {'referred_doctor': {'id': doctor.id, 'email': doctor.email, 'name': doctor.get_full_name()}},
            message=f'Report referred to Dr. {doctor.get_full_name()} successfully.'
        )
