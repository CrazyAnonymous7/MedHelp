"""
CNN sidecar API client for MedHelp report processing.

This client calls the standalone CNN service and normalizes responses so the
main Django flow can store a small additive conclusion without affecting
existing Gemini behavior.
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from typing import Any, Dict, Optional

import requests
from django.conf import settings

logger = logging.getLogger(__name__)


_CLASS_TO_CONCLUSION = {
    'PNEUMONIA': 'Pneumonia likely',
    'NORMAL': 'No pneumonia detected',
}


def _safe_float(value: Any) -> Optional[float]:
    try:
        if value is None:
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


@dataclass
class CNNPrediction:
    status: str
    conclusion: str = ''
    label: str = ''
    confidence: Optional[float] = None
    raw_response: Optional[Dict[str, Any]] = None
    error: str = ''


class CNNClient:
    """Tiny HTTP client for the external CNN prediction service."""

    def __init__(
        self,
        *,
        base_url: Optional[str] = None,
        timeout: Optional[float] = None,
        enabled: Optional[bool] = None,
    ) -> None:
        self.base_url = (
            base_url or getattr(settings, 'CNN_API_URL', 'http://localhost:5000')
        ).rstrip('/')
        self.timeout = float(
            timeout if timeout is not None else getattr(settings, 'CNN_API_TIMEOUT', 8.0)
        )
        self.enabled = bool(
            enabled if enabled is not None else getattr(settings, 'CNN_API_ENABLED', True)
        )

    def predict_file(self, file_path: str, filename: Optional[str] = None) -> CNNPrediction:
        """
        Predict pneumonia from an image file using the sidecar API.

        Returns a normalized CNNPrediction with status values:
        - success
        - failed
        - disabled
        """
        if not self.enabled:
            return CNNPrediction(status='disabled', error='CNN API integration is disabled.')

        if not file_path or not os.path.exists(file_path):
            return CNNPrediction(status='failed', error='Image file not found for CNN prediction.')

        endpoint = f'{self.base_url}/predict'

        try:
            with open(file_path, 'rb') as image_file:
                files = {'image': (filename or os.path.basename(file_path), image_file)}
                response = requests.post(endpoint, files=files, timeout=self.timeout)
            response.raise_for_status()
        except requests.RequestException as exc:
            logger.warning("CNN API request failed for '%s': %s", filename or file_path, exc)
            return CNNPrediction(status='failed', error=str(exc))

        try:
            payload = response.json()
        except ValueError:
            logger.warning("CNN API returned non-JSON response for '%s'.", filename or file_path)
            return CNNPrediction(status='failed', error='Invalid JSON response from CNN API.')

        prediction = self._parse_payload(payload)
        prediction.raw_response = payload
        return prediction

    def _parse_payload(self, payload: Dict[str, Any]) -> CNNPrediction:
        label = str(payload.get('class') or '').strip().upper()

        if not label and isinstance(payload.get('is_pneumonia'), bool):
            label = 'PNEUMONIA' if payload['is_pneumonia'] else 'NORMAL'

        confidence = _safe_float(payload.get('confidence'))
        if confidence is not None:
            confidence = max(0.0, min(1.0, confidence))

        if not label:
            return CNNPrediction(status='failed', error='CNN response missing class label.')

        conclusion = _CLASS_TO_CONCLUSION.get(label, label.title())

        return CNNPrediction(
            status='success',
            conclusion=conclusion,
            label=label,
            confidence=confidence,
        )
