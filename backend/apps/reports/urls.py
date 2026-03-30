"""
MedHelp Report URLs
"""

from django.urls import path

from .views import (
    ReportUploadView,
    ReportListView,
    ReportDetailView,
    ReportDownloadView,
    ReportDeleteView,
    ReportStatusView,
    DoctorCaseListView,
    ReportFeedbackListView,
    DoctorFeedbackCreateView,
    ReferToDoctorView,
)

app_name = 'reports'

urlpatterns = [
    path('upload/', ReportUploadView.as_view(), name='upload'),
    path('', ReportListView.as_view(), name='list'),
    path('doctor/cases/', DoctorCaseListView.as_view(), name='doctor_cases'),
    path('<int:id>/', ReportDetailView.as_view(), name='detail'),
    path('<int:id>/download/', ReportDownloadView.as_view(), name='download'),
    path('<int:id>/status/', ReportStatusView.as_view(), name='status'),
    path('<int:id>/delete/', ReportDeleteView.as_view(), name='delete'),
    path('<int:id>/feedback/', ReportFeedbackListView.as_view(), name='report_feedback_list'),
    path('<int:id>/feedback/create/', DoctorFeedbackCreateView.as_view(), name='report_feedback_create'),
    path('<int:id>/refer/', ReferToDoctorView.as_view(), name='refer_to_doctor'),
]
