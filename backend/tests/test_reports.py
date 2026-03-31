"""
MedHelp Report Tests
"""

import pytest
import requests
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework import status

from apps.reports.models import XRayReport


@pytest.mark.django_db
class TestReportUpload:
    """Tests for report upload."""
    
    def test_upload_pdf_success(self, authenticated_client):
        """Test successful PDF upload."""
        pdf_content = b'%PDF-1.4 test pdf content'
        pdf_file = SimpleUploadedFile(
            name='test_xray.pdf',
            content=pdf_content,
            content_type='application/pdf'
        )
        
        response = authenticated_client.post(
            '/api/reports/upload/',
            {'file': pdf_file},
            format='multipart'
        )
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['success'] is True
        assert XRayReport.objects.count() == 1
        report = XRayReport.objects.first()
        assert report.cnn_status == XRayReport.CNNStatus.NOT_APPLICABLE
    
    def test_upload_image_success(self, authenticated_client):
        """Test successful image upload."""
        # Create a minimal PNG
        png_content = b'\x89PNG\r\n\x1a\n' + b'\x00' * 100
        image_file = SimpleUploadedFile(
            name='test_xray.png',
            content=png_content,
            content_type='image/png'
        )
        
        response = authenticated_client.post(
            '/api/reports/upload/',
            {'file': image_file},
            format='multipart'
        )
        
        assert response.status_code == status.HTTP_201_CREATED

    def test_upload_image_cnn_failure_is_graceful(self, authenticated_client, monkeypatch):
        """CNN API errors must not break image upload flow."""
        def mock_cnn_post(*args, **kwargs):
            raise requests.RequestException('CNN unavailable')

        monkeypatch.setattr('apps.reports.cnn_client.requests.post', mock_cnn_post)

        png_content = b'\x89PNG\r\n\x1a\n' + b'\x00' * 100
        image_file = SimpleUploadedFile(
            name='test_xray.png',
            content=png_content,
            content_type='image/png'
        )

        response = authenticated_client.post(
            '/api/reports/upload/',
            {'file': image_file},
            format='multipart'
        )

        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['data']['cnn_status'] == XRayReport.CNNStatus.FAILED
        report = XRayReport.objects.get(id=response.data['data']['id'])
        assert report.cnn_status == XRayReport.CNNStatus.FAILED
    
    def test_upload_invalid_file_type(self, authenticated_client):
        """Test upload with invalid file type."""
        txt_file = SimpleUploadedFile(
            name='test.txt',
            content=b'text content',
            content_type='text/plain'
        )
        
        response = authenticated_client.post(
            '/api/reports/upload/',
            {'file': txt_file},
            format='multipart'
        )
        
        # Should fail validation
        assert response.status_code == status.HTTP_400_BAD_REQUEST
    
    def test_upload_unauthenticated(self, api_client):
        """Test upload without authentication."""
        pdf_file = SimpleUploadedFile(
            name='test.pdf',
            content=b'%PDF-1.4',
            content_type='application/pdf'
        )
        
        response = api_client.post(
            '/api/reports/upload/',
            {'file': pdf_file},
            format='multipart'
        )
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestReportList:
    """Tests for report list."""
    
    def test_list_own_reports(self, authenticated_client, sample_report):
        """Test listing own reports."""
        response = authenticated_client.get('/api/reports/')
        
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['data']['results']) == 1
    
    def test_list_reports_empty(self, authenticated_client):
        """Test listing reports when none exist."""
        response = authenticated_client.get('/api/reports/')
        
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['data']['results']) == 0
    
    def test_list_other_user_reports_not_visible(self, authenticated_client, admin_user, db):
        """Test that other user's reports are not visible."""
        # Create a report for admin user
        from django.core.files.uploadedfile import SimpleUploadedFile
        XRayReport.objects.create(
            user=admin_user,
            file=SimpleUploadedFile('admin.pdf', b'%PDF', 'application/pdf'),
            original_filename='admin.pdf',
            file_type='pdf',
            ai_status='pending',
        )
        
        # Regular user should not see it
        response = authenticated_client.get('/api/reports/')
        
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['data']['results']) == 0


@pytest.mark.django_db
class TestReportDetail:
    """Tests for report detail."""
    
    def test_get_report_detail(self, authenticated_client, sample_report):
        """Test getting report details."""
        response = authenticated_client.get(f'/api/reports/{sample_report.id}/')
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['data']['id'] == sample_report.id
        assert 'cnn_conclusion' in response.data['data']
        assert 'cnn_label' in response.data['data']
        assert 'cnn_confidence' in response.data['data']
        assert 'cnn_status' in response.data['data']
    
    def test_get_other_user_report_forbidden(self, authenticated_client, admin_user, db):
        """Test accessing other user's report."""
        from django.core.files.uploadedfile import SimpleUploadedFile
        other_report = XRayReport.objects.create(
            user=admin_user,
            file=SimpleUploadedFile('other.pdf', b'%PDF', 'application/pdf'),
            original_filename='other.pdf',
            file_type='pdf',
            ai_status='pending',
        )
        
        response = authenticated_client.get(f'/api/reports/{other_report.id}/')
        
        assert response.status_code == status.HTTP_404_NOT_FOUND
    
    def test_get_nonexistent_report(self, authenticated_client):
        """Test getting non-existent report."""
        response = authenticated_client.get('/api/reports/99999/')
        
        assert response.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.django_db
class TestReportStatus:
    """Tests for report status endpoint."""
    
    def test_get_report_status(self, authenticated_client, sample_report):
        """Test getting report processing status."""
        response = authenticated_client.get(f'/api/reports/{sample_report.id}/status/')
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['data']['status'] == 'completed'
        assert response.data['data']['is_processed'] is True


@pytest.mark.django_db
class TestReportDelete:
    """Tests for report deletion."""
    
    def test_delete_own_report(self, authenticated_client, sample_report):
        """Test deleting own report."""
        report_id = sample_report.id
        
        response = authenticated_client.delete(f'/api/reports/{report_id}/delete/')
        
        assert response.status_code == status.HTTP_200_OK
        assert not XRayReport.objects.filter(id=report_id).exists()
    
    def test_delete_other_user_report(self, authenticated_client, admin_user, db):
        """Test deleting other user's report."""
        from django.core.files.uploadedfile import SimpleUploadedFile
        other_report = XRayReport.objects.create(
            user=admin_user,
            file=SimpleUploadedFile('other.pdf', b'%PDF', 'application/pdf'),
            original_filename='other.pdf',
            file_type='pdf',
            ai_status='pending',
        )
        
        response = authenticated_client.delete(f'/api/reports/{other_report.id}/delete/')
        
        assert response.status_code == status.HTTP_404_NOT_FOUND
        assert XRayReport.objects.filter(id=other_report.id).exists()
