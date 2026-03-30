"""
MedHelp Reports Admin Configuration
"""

from django.contrib import admin
from django.utils.html import format_html

from .models import AIAnalysis, AIQuestion, ReportChunk, XRayReport, DoctorFeedback


@admin.register(XRayReport)
class XRayReportAdmin(admin.ModelAdmin):
    """Admin for X-Ray Reports."""
    
    list_display = [
        'id',
        'user_email',
        'original_filename',
        'file_type',
        'ai_status_badge',
        'has_analysis',
        'created_at',
    ]
    
    list_filter = ['ai_status', 'file_type', 'created_at']
    search_fields = ['user__email', 'original_filename']
    readonly_fields = ['created_at', 'updated_at', 'file_size']
    ordering = ['-created_at']
    
    fieldsets = (
        (None, {
            'fields': ('user', 'referred_doctor', 'file', 'original_filename', 'file_type', 'file_size')
        }),
        ('Processing', {
            'fields': ('ai_status', 'processing_error', 'extracted_text')
        }),
        ('Metadata', {
            'fields': ('metadata', 'tenant_id'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def user_email(self, obj):
        return obj.user.email
    user_email.short_description = 'User'
    user_email.admin_order_field = 'user__email'
    
    def ai_status_badge(self, obj):
        colors = {
            'pending': '#f6e05e',
            'processing': '#63b3ed',
            'completed': '#68d391',
            'failed': '#fc8181',
        }
        color = colors.get(obj.ai_status, '#a0aec0')
        return format_html(
            '<span style="background-color: {}; padding: 3px 8px; border-radius: 3px;">{}</span>',
            color,
            obj.ai_status.capitalize()
        )
    ai_status_badge.short_description = 'Status'
    
    def has_analysis(self, obj):
        return hasattr(obj, 'analysis') and obj.analysis is not None
    has_analysis.boolean = True
    has_analysis.short_description = 'Analyzed'


@admin.register(AIAnalysis)
class AIAnalysisAdmin(admin.ModelAdmin):
    """Admin for AI Analyses."""
    
    list_display = ['id', 'report_id', 'confidence_score', 'created_at']
    list_filter = ['created_at']
    search_fields = ['report__original_filename', 'summary']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        (None, {
            'fields': ('report', 'summary', 'confidence_score')
        }),
        ('Findings', {
            'fields': ('findings', 'concerns', 'recommendations')
        }),
        ('Disclaimer', {
            'fields': ('disclaimer',)
        }),
        ('Debug', {
            'fields': ('raw_response',),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(AIQuestion)
class AIQuestionAdmin(admin.ModelAdmin):
    """Admin for AI Questions."""
    
    list_display = ['id', 'report_id', 'question_preview', 'is_answered', 'created_at']
    list_filter = ['is_answered', 'created_at']
    search_fields = ['question_text', 'ai_answer']
    readonly_fields = ['created_at', 'answered_at']
    
    def question_preview(self, obj):
        return obj.question_text[:50] + '...' if len(obj.question_text) > 50 else obj.question_text
    question_preview.short_description = 'Question'


@admin.register(ReportChunk)
class ReportChunkAdmin(admin.ModelAdmin):
    """Admin for Report Chunks."""
    
    list_display = ['id', 'report_id', 'chunk_index', 'text_preview', 'has_embedding']
    list_filter = ['report']
    search_fields = ['chunk_text']
    readonly_fields = ['created_at']
    ordering = ['report', 'chunk_index']
    
    def text_preview(self, obj):
        return obj.chunk_text[:80] + '...' if len(obj.chunk_text) > 80 else obj.chunk_text
    text_preview.short_description = 'Text'
    
    def has_embedding(self, obj):
        if isinstance(obj.embedding, list):
            return len(obj.embedding) > 0
        return obj.embedding is not None
    has_embedding.boolean = True
    has_embedding.short_description = 'Embedded'


@admin.register(DoctorFeedback)
class DoctorFeedbackAdmin(admin.ModelAdmin):
    """Admin for Doctor Feedback."""
    
    list_display = ['id', 'report_id', 'doctor_email', 'feedback_preview', 'created_at']
    list_filter = ['created_at']
    search_fields = ['doctor__email', 'feedback_text']
    readonly_fields = ['created_at', 'updated_at']
    
    def doctor_email(self, obj):
        return obj.doctor.email
    doctor_email.short_description = 'Doctor'
    
    def feedback_preview(self, obj):
        return obj.feedback_text[:80] + '...' if len(obj.feedback_text) > 80 else obj.feedback_text
    feedback_preview.short_description = 'Feedback'
