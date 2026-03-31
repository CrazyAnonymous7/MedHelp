"""
Tests for CNN sidecar client integration behavior.
"""

from unittest.mock import Mock, patch

import pytest
import requests
from django.test import override_settings

from apps.reports.cnn_client import CNNClient


def _create_test_image(tmp_path):
    image_path = tmp_path / 'xray.png'
    image_path.write_bytes(b'\x89PNG\r\n\x1a\n')
    return image_path


def test_predict_file_success_parses_response(tmp_path):
    """Client should normalize successful sidecar responses."""
    image_path = _create_test_image(tmp_path)

    response = Mock()
    response.raise_for_status.return_value = None
    response.json.return_value = {
        'class': 'PNEUMONIA',
        'confidence': 0.91,
        'is_pneumonia': True,
    }

    with patch('apps.reports.cnn_client.requests.post', return_value=response):
        client = CNNClient(base_url='http://localhost:5000', timeout=1.0, enabled=True)
        result = client.predict_file(str(image_path), 'xray.png')

    assert result.status == 'success'
    assert result.label == 'PNEUMONIA'
    assert result.conclusion == 'Pneumonia likely'
    assert result.confidence == pytest.approx(0.91)


@override_settings(CNN_API_ENABLED=False)
def test_predict_file_respects_disabled_setting(tmp_path):
    """Client should short-circuit when integration is disabled."""
    image_path = _create_test_image(tmp_path)
    client = CNNClient()

    result = client.predict_file(str(image_path), 'xray.png')

    assert result.status == 'disabled'
    assert result.conclusion == ''


def test_predict_file_handles_request_failure(tmp_path):
    """Client should gracefully handle sidecar request errors."""
    image_path = _create_test_image(tmp_path)

    with patch(
        'apps.reports.cnn_client.requests.post',
        side_effect=requests.RequestException('connection failed'),
    ):
        client = CNNClient(base_url='http://localhost:5000', timeout=1.0, enabled=True)
        result = client.predict_file(str(image_path), 'xray.png')

    assert result.status == 'failed'
    assert result.conclusion == ''
