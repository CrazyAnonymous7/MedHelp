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
)

app_name = 'reports'

urlpatterns = [
    path('upload/', ReportUploadView.as_view(), name='upload'),
    path('', ReportListView.as_view(), name='list'),
    path('<int:id>/', ReportDetailView.as_view(), name='detail'),
    path('<int:id>/download/', ReportDownloadView.as_view(), name='download'),
    path('<int:id>/status/', ReportStatusView.as_view(), name='status'),
    path('<int:id>/delete/', ReportDeleteView.as_view(), name='delete'),
]
