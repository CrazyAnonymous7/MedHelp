"""
MedHelp Report Serializers
Serializers for X-ray reports, analyses, and Q&A.
"""

import os
from django.conf import settings
from rest_framework import serializers

from .models import AIAnalysis, AIQuestion, ReportChunk, XRayReport


# =============================================================================
# REPORT SERIALIZERS
# =============================================================================

class ReportUploadSerializer(serializers.ModelSerializer):
    """
    Serializer for report upload.
    
    Validates file type and size.
    """
    
    file = serializers.FileField(required=True)
    
    class Meta:
        model = XRayReport
        fields = ['file']
    
    def validate_file(self, value):
        """Validate file type and size."""
        # Check file size
        max_size = getattr(settings, 'MAX_UPLOAD_SIZE', 52428800)  # 50MB default
        if value.size > max_size:
            raise serializers.ValidationError(
                f"File size ({value.size / 1024 / 1024:.1f}MB) exceeds "
                f"maximum allowed size ({max_size / 1024 / 1024:.0f}MB)."
            )
        
        # Check file extension
        ext = os.path.splitext(value.name)[1].lower()
        allowed_extensions = ['.pdf', '.png', '.jpg', '.jpeg', '.tiff', '.tif']
        
        if ext not in allowed_extensions:
            raise serializers.ValidationError(
                f"File type '{ext}' is not supported. "
                f"Allowed types: {', '.join(allowed_extensions)}"
            )
        
        # Determine file type
        if ext == '.pdf':
            self.context['file_type'] = XRayReport.FileType.PDF
        else:
            self.context['file_type'] = XRayReport.FileType.IMAGE
        
        return value
    
    def create(self, validated_data):
        """Create report with extracted metadata."""
        file = validated_data['file']
        
        report = XRayReport.objects.create(
            user=self.context['request'].user,
            file=file,
            original_filename=file.name,
            file_type=self.context.get('file_type', XRayReport.FileType.PDF),
            file_size=file.size,
            ai_status=XRayReport.Status.PENDING,
            tenant_id=getattr(self.context['request'].user, 'tenant_id', None),
        )
        
        return report


class AIAnalysisSerializer(serializers.ModelSerializer):
    """
    Serializer for AI analysis results.
    """
    
    class Meta:
        model = AIAnalysis
        fields = [
            'id',
            'summary',
            'findings',
            'concerns',
            'recommendations',
            'disclaimer',
            'confidence_score',
            'created_at',
            'updated_at',
        ]
        read_only_fields = fields


class AIQuestionSerializer(serializers.ModelSerializer):
    """
    Serializer for AI Q&A.
    """
    
    class Meta:
        model = AIQuestion
        fields = [
            'id',
            'question_text',
            'ai_answer',
            'citations',
            'is_answered',
            'created_at',
            'answered_at',
        ]
        read_only_fields = [
            'id',
            'ai_answer',
            'citations',
            'is_answered',
            'created_at',
            'answered_at',
        ]


class AIQuestionCreateSerializer(serializers.Serializer):
    """
    Serializer for creating a new question.
    """
    
    question = serializers.CharField(
        required=True,
        min_length=5,
        max_length=1000,
        help_text="Your question about the report"
    )
    
    def validate_question(self, value):
        """Validate question content."""
        value = value.strip()
        if len(value) < 5:
            raise serializers.ValidationError(
                "Question must be at least 5 characters long."
            )
        return value


class ReportChunkSerializer(serializers.ModelSerializer):
    """
    Serializer for report chunks (internal use).
    """
    
    class Meta:
        model = ReportChunk
        fields = [
            'id',
            'chunk_index',
            'chunk_text',
            'page_number',
            'metadata',
        ]
        read_only_fields = fields


class ReportListSerializer(serializers.ModelSerializer):
    """
    Serializer for report list view.
    
    Provides summary information without full analysis.
    """
    
    has_analysis = serializers.SerializerMethodField()
    questions_count = serializers.SerializerMethodField()
    
    class Meta:
        model = XRayReport
        fields = [
            'id',
            'original_filename',
            'file_type',
            'file_size',
            'ai_status',
            'has_analysis',
            'questions_count',
            'created_at',
            'updated_at',
        ]
    
    def get_has_analysis(self, obj):
        return hasattr(obj, 'analysis') and obj.analysis is not None
    
    def get_questions_count(self, obj):
        return obj.questions.count()


class ReportDetailSerializer(serializers.ModelSerializer):
    """
    Serializer for report detail view.
    
    Includes full analysis and questions.
    """
    
    analysis = AIAnalysisSerializer(read_only=True)
    questions = AIQuestionSerializer(many=True, read_only=True)
    file_url = serializers.SerializerMethodField()
    
    class Meta:
        model = XRayReport
        fields = [
            'id',
            'original_filename',
            'file',
            'file_url',
            'file_type',
            'file_size',
            'ai_status',
            'processing_error',
            'extracted_text',
            'metadata',
            'analysis',
            'questions',
            'created_at',
            'updated_at',
        ]
        read_only_fields = fields
    
    def get_file_url(self, obj):
        """Return full URL for the uploaded file."""
        if obj.file:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.file.url)
            return obj.file.url
        return None


class ReportDownloadSerializer(serializers.Serializer):
    """
    Serializer for report download options.
    """
    
    format = serializers.ChoiceField(
        choices=['pdf', 'docx'],
        default='pdf',
        help_text="Download format"
    )
    include_original = serializers.BooleanField(
        default=False,
        help_text="Include original report as attachment"
    )
