"""
MedHelp Report Models
Models for X-ray reports, AI analyses, Q&A, and vector storage.
"""

import os
import uuid
from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

# Vector field with SQLite fallback
try:
    from pgvector.django import VectorField
    HAS_PGVECTOR = True
except ImportError:
    HAS_PGVECTOR = False
    VectorField = None


def report_upload_path(instance, filename):
    """
    Generate secure upload path for reports.
    Format: reports/{user_id}/{uuid}_{filename}
    """
    ext = os.path.splitext(filename)[1].lower()
    unique_id = uuid.uuid4().hex[:8]
    safe_filename = f"{unique_id}_{filename}"
    return os.path.join('reports', str(instance.user_id), safe_filename)


class XRayReport(models.Model):
    """
    X-Ray Report model.
    
    Stores uploaded lung X-ray reports (PDF or image) with processing status.
    """
    
    class Status(models.TextChoices):
        PENDING = 'pending', _('Pending')
        PROCESSING = 'processing', _('Processing')
        COMPLETED = 'completed', _('Completed')
        FAILED = 'failed', _('Failed')
    
    class FileType(models.TextChoices):
        PDF = 'pdf', _('PDF')
        IMAGE = 'image', _('Image')

    class CNNStatus(models.TextChoices):
        NOT_RUN = 'not_run', _('Not Run')
        SUCCESS = 'success', _('Success')
        FAILED = 'failed', _('Failed')
        DISABLED = 'disabled', _('Disabled')
        NOT_APPLICABLE = 'not_applicable', _('Not Applicable')
    
    # Relationships
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='reports',
        db_index=True
    )
    referred_doctor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_reports',
        help_text=_('Doctor assigned to review this report')
    )
    
    # File fields
    file = models.FileField(
        upload_to=report_upload_path,
        help_text=_('Uploaded X-ray report file (PDF or image)')
    )
    original_filename = models.CharField(
        max_length=255,
        help_text=_('Original filename as uploaded')
    )
    file_type = models.CharField(
        max_length=10,
        choices=FileType.choices,
        default=FileType.PDF
    )
    file_size = models.PositiveIntegerField(
        default=0,
        help_text=_('File size in bytes')
    )
    
    # Processing fields
    ai_status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True
    )
    processing_error = models.TextField(
        blank=True,
        help_text=_('Error message if processing failed')
    )

    # CNN sidecar analysis fields (additive to Gemini flow)
    cnn_status = models.CharField(
        max_length=20,
        choices=CNNStatus.choices,
        default=CNNStatus.NOT_RUN,
        help_text=_('CNN sidecar analysis status')
    )
    cnn_label = models.CharField(
        max_length=32,
        blank=True,
        help_text=_('Raw class label returned by CNN model')
    )
    cnn_confidence = models.FloatField(
        null=True,
        blank=True,
        help_text=_('CNN confidence score (0-1)')
    )
    cnn_conclusion = models.CharField(
        max_length=255,
        blank=True,
        help_text=_('One-line CNN conclusion')
    )
    
    # Extracted content
    extracted_text = models.TextField(
        blank=True,
        help_text=_('Text extracted from the report')
    )
    
    # Metadata
    metadata = models.JSONField(
        default=dict,
        blank=True,
        help_text=_('Additional metadata (pages, OCR info, etc.)')
    )
    
    # Multi-tenancy (future SaaS)
    tenant_id = models.CharField(
        max_length=64,
        blank=True,
        null=True,
        db_index=True
    )
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = _('X-Ray Report')
        verbose_name_plural = _('X-Ray Reports')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'ai_status']),
            models.Index(fields=['created_at']),
            models.Index(fields=['tenant_id', 'user']),
        ]
    
    def __str__(self):
        return f"Report {self.id} - {self.original_filename}"
    
    @property
    def is_processed(self):
        return self.ai_status == self.Status.COMPLETED
    
    @property
    def has_analysis(self):
        return hasattr(self, 'analysis') and self.analysis is not None
    
    def delete(self, *args, **kwargs):
        """Delete file when model is deleted."""
        if self.file:
            if os.path.isfile(self.file.path):
                os.remove(self.file.path)
        super().delete(*args, **kwargs)


class AIAnalysis(models.Model):
    """
    AI Analysis model.
    
    Stores AI-generated analysis of an X-ray report.
    """
    
    # Relationship
    report = models.OneToOneField(
        XRayReport,
        on_delete=models.CASCADE,
        related_name='analysis'
    )
    
    # Analysis content
    summary = models.TextField(
        help_text=_('AI-generated summary of the report')
    )
    
    findings = models.JSONField(
        default=list,
        help_text=_('List of identified findings')
    )
    
    concerns = models.JSONField(
        default=list,
        help_text=_('List of potential concerns')
    )
    
    recommendations = models.JSONField(
        default=list,
        blank=True,
        help_text=_('AI suggestions for follow-up')
    )
    
    # Mandatory disclaimer
    disclaimer = models.TextField(
        default='',
        help_text=_('Medical disclaimer text')
    )
    
    # Confidence metrics
    confidence_score = models.FloatField(
        default=0.0,
        help_text=_('AI confidence score (0-1)')
    )
    
    # Raw AI response (for debugging)
    raw_response = models.JSONField(
        default=dict,
        blank=True,
        help_text=_('Raw AI response for debugging')
    )
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = _('AI Analysis')
        verbose_name_plural = _('AI Analyses')
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Analysis for Report {self.report_id}"
    
    def save(self, *args, **kwargs):
        """Ensure disclaimer is always set."""
        if not self.disclaimer:
            self.disclaimer = getattr(settings, 'MEDICAL_DISCLAIMER', '')
        super().save(*args, **kwargs)


class AIQuestion(models.Model):
    """
    AI Question model.
    
    Stores user questions and AI answers about a specific report.
    Uses RAG for contextual answers.
    """
    
    # Relationship
    report = models.ForeignKey(
        XRayReport,
        on_delete=models.CASCADE,
        related_name='questions'
    )
    
    # Question/Answer content
    question_text = models.TextField(
        help_text=_('User\'s question about the report')
    )
    
    ai_answer = models.TextField(
        blank=True,
        help_text=_('AI-generated answer')
    )
    
    # Citations from RAG
    citations = models.JSONField(
        default=list,
        blank=True,
        help_text=_('Source citations from RAG retrieval')
    )
    
    # Processing status
    is_answered = models.BooleanField(default=False)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    answered_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        verbose_name = _('AI Question')
        verbose_name_plural = _('AI Questions')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['report', 'created_at']),
        ]
    
    def __str__(self):
        return f"Q: {self.question_text[:50]}..."


class ReportChunk(models.Model):
    """
    Report Chunk model.
    
    Stores chunked text with embeddings for RAG retrieval.
    Uses pgvector in production, JSON fallback in development.
    """
    
    # Relationship
    report = models.ForeignKey(
        XRayReport,
        on_delete=models.CASCADE,
        related_name='chunks'
    )
    
    # Chunk content
    chunk_index = models.PositiveIntegerField(
        help_text=_('Position of chunk in document')
    )
    
    chunk_text = models.TextField(
        help_text=_('Text content of the chunk')
    )
    
    # Page tracking (for PDFs)
    page_number = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text=_('Source page number')
    )
    
    # Metadata
    metadata = models.JSONField(
        default=dict,
        blank=True
    )
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = _('Report Chunk')
        verbose_name_plural = _('Report Chunks')
        ordering = ['report', 'chunk_index']
        indexes = [
            models.Index(fields=['report', 'chunk_index']),
        ]
        unique_together = [['report', 'chunk_index']]
    
    def __str__(self):
        return f"Chunk {self.chunk_index} of Report {self.report_id}"


# Conditional embedding field based on database backend
if HAS_PGVECTOR and getattr(settings, 'USE_PGVECTOR', False):
    # Production: Use pgvector
    ReportChunk.add_to_class(
        'embedding',
        VectorField(
            dimensions=getattr(settings, 'EMBEDDING_DIMENSION', 384),
            null=True,
            blank=True,
            help_text=_('Vector embedding for similarity search')
        )
    )
else:
    # Development: Use JSON fallback
    ReportChunk.add_to_class(
        'embedding',
        models.JSONField(
            default=list,
            blank=True,
            help_text=_('Vector embedding stored as JSON array')
        )
    )


class DoctorFeedback(models.Model):
    """
    Doctor feedback on a patient's X-ray report.
    One feedback entry per report per assigned doctor.
    """
    
    report = models.ForeignKey(
        XRayReport,
        on_delete=models.CASCADE,
        related_name='doctor_feedbacks'
    )
    doctor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='feedbacks_given'
    )
    feedback_text = models.TextField(
        help_text=_('Doctor\'s feedback/comments on the report')
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = _('Doctor Feedback')
        verbose_name_plural = _('Doctor Feedbacks')
        ordering = ['-created_at']
        unique_together = [['report', 'doctor']]
    
    def __str__(self):
        return f"Feedback by {self.doctor.email} on Report {self.report_id}"
