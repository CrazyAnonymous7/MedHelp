"""
MedHelp Test Fixtures
Shared fixtures for pytest.
"""

import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

User = get_user_model()


@pytest.fixture
def api_client():
    """Return an unauthenticated API client."""
    return APIClient()


@pytest.fixture
def user_data():
    """Return test user data."""
    return {
        'email': 'test@example.com',
        'password': 'TestPassword123!',
        'name': 'Test User',
    }


@pytest.fixture
def user(db, user_data):
    """Create and return a test user."""
    user = User.objects.create_user(
        email=user_data['email'],
        password=user_data['password'],
        name=user_data['name'],
    )
    return user


@pytest.fixture
def authenticated_client(api_client, user):
    """Return an authenticated API client."""
    refresh = RefreshToken.for_user(user)
    api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')
    return api_client


@pytest.fixture
def admin_user(db):
    """Create and return a superuser."""
    return User.objects.create_superuser(
        email='admin@example.com',
        password='AdminPassword123!',
        name='Admin User',
    )


@pytest.fixture
def mock_gemini_response(mocker):
    """Mock Gemini API response."""
    mock = mocker.patch('apps.rag_engine.gemini_client.GeminiClient.generate_content')
    mock.return_value = "This is a mocked AI response."
    return mock


@pytest.fixture
def mock_gemini_structured(mocker):
    """Mock Gemini structured response."""
    mock = mocker.patch('apps.rag_engine.gemini_client.GeminiClient.generate_structured_content')
    mock.return_value = {
        'summary': 'Test summary for the X-ray report.',
        'findings': ['Finding 1', 'Finding 2'],
        'concerns': ['Area of attention'],
        'recommendations': ['Consult a healthcare professional'],
    }
    return mock


@pytest.fixture
def mock_embeddings(mocker):
    """Mock embedding service."""
    mock = mocker.patch('apps.rag_engine.embeddings.EmbeddingService.embed')
    # Return a simple embedding vector
    mock.return_value = [[0.1] * 384]
    return mock


@pytest.fixture
def sample_report(db, user):
    """Create a sample X-ray report."""
    from apps.reports.models import XRayReport
    from django.core.files.uploadedfile import SimpleUploadedFile
    
    # Create a simple fake PDF content
    fake_pdf = SimpleUploadedFile(
        name='test_report.pdf',
        content=b'%PDF-1.4 fake pdf content',
        content_type='application/pdf'
    )
    
    report = XRayReport.objects.create(
        user=user,
        file=fake_pdf,
        original_filename='test_report.pdf',
        file_type=XRayReport.FileType.PDF,
        file_size=len(fake_pdf),
        ai_status=XRayReport.Status.COMPLETED,
        extracted_text='This is extracted text from the test X-ray report.'
    )
    
    return report


@pytest.fixture
def sample_report_with_chunks(sample_report, db):
    """Create a sample report with chunks."""
    from apps.reports.models import ReportChunk
    
    chunks = [
        ReportChunk.objects.create(
            report=sample_report,
            chunk_index=0,
            chunk_text='Chest X-ray examination results.',
            embedding=[0.1] * 384,
        ),
        ReportChunk.objects.create(
            report=sample_report,
            chunk_index=1,
            chunk_text='Lungs appear clear with no infiltrates.',
            embedding=[0.2] * 384,
        ),
    ]
    
    return sample_report, chunks


@pytest.fixture
def sample_analysis(sample_report, db):
    """Create a sample AI analysis."""
    from apps.reports.models import AIAnalysis
    
    analysis = AIAnalysis.objects.create(
        report=sample_report,
        summary='Test summary of the X-ray report findings.',
        findings=['Finding 1: Normal appearance', 'Finding 2: No abnormalities'],
        concerns=['No significant concerns'],
        recommendations=['Consult a healthcare professional for evaluation'],
        disclaimer='This is a test disclaimer.',
        confidence_score=0.85,
    )
    
    return analysis
