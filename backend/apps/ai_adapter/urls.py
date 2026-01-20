"""
MedHelp AI Adapter URLs
"""

from django.urls import path

from .views import (
    AnalyzeReportView,
    AskQuestionView,
    GetAnalysisView,
    GetQuestionsView,
)

app_name = 'ai'

urlpatterns = [
    path('analyze/<int:report_id>/', AnalyzeReportView.as_view(), name='analyze'),
    path('ask/<int:report_id>/', AskQuestionView.as_view(), name='ask'),
    path('analysis/<int:report_id>/', GetAnalysisView.as_view(), name='get_analysis'),
    path('questions/<int:report_id>/', GetQuestionsView.as_view(), name='get_questions'),
]
