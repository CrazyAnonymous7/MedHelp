"""
MedHelp AI Endpoint Tests
"""

import pytest
from rest_framework import status


@pytest.mark.django_db
class TestAIAnalysis:
    """Tests for AI analysis endpoint."""
    
    def test_analyze_report_success(
        self,
        authenticated_client,
        sample_report_with_chunks,
        mock_gemini_structured
    ):
        """Test successful report analysis."""
        report, _ = sample_report_with_chunks
        
        response = authenticated_client.post(f'/api/ai/analyze/{report.id}/')
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['success'] is True
        assert 'summary' in response.data['data']
    
    def test_analyze_unprocessed_report(self, authenticated_client, user, db):
        """Test analyzing report that's still processing."""
        from apps.reports.models import XRayReport
        from django.core.files.uploadedfile import SimpleUploadedFile
        
        report = XRayReport.objects.create(
            user=user,
            file=SimpleUploadedFile('test.pdf', b'%PDF', 'application/pdf'),
            original_filename='test.pdf',
            file_type='pdf',
            ai_status=XRayReport.Status.PROCESSING,
        )
        
        response = authenticated_client.post(f'/api/ai/analyze/{report.id}/')
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'processing' in response.data['message'].lower()
    
    def test_analyze_other_user_report(self, authenticated_client, admin_user, db):
        """Test analyzing other user's report."""
        from apps.reports.models import XRayReport
        from django.core.files.uploadedfile import SimpleUploadedFile
        
        other_report = XRayReport.objects.create(
            user=admin_user,
            file=SimpleUploadedFile('other.pdf', b'%PDF', 'application/pdf'),
            original_filename='other.pdf',
            file_type='pdf',
            ai_status=XRayReport.Status.COMPLETED,
        )
        
        response = authenticated_client.post(f'/api/ai/analyze/{other_report.id}/')
        
        assert response.status_code == status.HTTP_404_NOT_FOUND
    
    def test_analyze_nonexistent_report(self, authenticated_client):
        """Test analyzing non-existent report."""
        response = authenticated_client.post('/api/ai/analyze/99999/')
        
        assert response.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.django_db
class TestAIQuestion:
    """Tests for AI Q&A endpoint."""
    
    def test_ask_question_success(
        self,
        authenticated_client,
        sample_report_with_chunks,
        mock_gemini_response
    ):
        """Test successful question answering."""
        report, _ = sample_report_with_chunks
        
        response = authenticated_client.post(
            f'/api/ai/ask/{report.id}/',
            {'question': 'What does the report show?'}
        )
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['success'] is True
        assert 'ai_answer' in response.data['data']
    
    def test_ask_question_empty(self, authenticated_client, sample_report):
        """Test asking empty question."""
        response = authenticated_client.post(
            f'/api/ai/ask/{sample_report.id}/',
            {'question': ''}
        )
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
    
    def test_ask_question_too_short(self, authenticated_client, sample_report):
        """Test asking very short question."""
        response = authenticated_client.post(
            f'/api/ai/ask/{sample_report.id}/',
            {'question': 'Hi'}
        )
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
    
    def test_ask_question_other_user_report(self, authenticated_client, admin_user, db):
        """Test asking question about other user's report."""
        from apps.reports.models import XRayReport
        from django.core.files.uploadedfile import SimpleUploadedFile
        
        other_report = XRayReport.objects.create(
            user=admin_user,
            file=SimpleUploadedFile('other.pdf', b'%PDF', 'application/pdf'),
            original_filename='other.pdf',
            file_type='pdf',
            ai_status=XRayReport.Status.COMPLETED,
        )
        
        response = authenticated_client.post(
            f'/api/ai/ask/{other_report.id}/',
            {'question': 'What does it show?'}
        )
        
        assert response.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.django_db
class TestGetAnalysis:
    """Tests for getting existing analysis."""
    
    def test_get_analysis_success(self, authenticated_client, sample_analysis):
        """Test getting existing analysis."""
        response = authenticated_client.get(
            f'/api/ai/analysis/{sample_analysis.report.id}/'
        )
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['data']['summary'] == sample_analysis.summary
    
    def test_get_analysis_not_exists(self, authenticated_client, sample_report):
        """Test getting analysis when none exists."""
        response = authenticated_client.get(f'/api/ai/analysis/{sample_report.id}/')
        
        assert response.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.django_db
class TestGetQuestions:
    """Tests for getting question history."""
    
    def test_get_questions_empty(self, authenticated_client, sample_report):
        """Test getting questions when none exist."""
        response = authenticated_client.get(
            f'/api/ai/questions/{sample_report.id}/'
        )
        
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['data']) == 0
    
    def test_get_questions_with_history(
        self,
        authenticated_client,
        sample_report,
        db
    ):
        """Test getting questions with history."""
        from apps.reports.models import AIQuestion
        
        AIQuestion.objects.create(
            report=sample_report,
            question_text='Test question?',
            ai_answer='Test answer.',
            is_answered=True,
        )
        
        response = authenticated_client.get(
            f'/api/ai/questions/{sample_report.id}/'
        )
        
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['data']) == 1
