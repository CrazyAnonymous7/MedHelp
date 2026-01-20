"""
MedHelp Security Middleware
Provides security headers, request logging, and PHI-safe filtering.
"""

import logging
import re
import time
import uuid
from typing import Any, Optional

from django.conf import settings
from django.http import HttpRequest, HttpResponse
from django.utils.deprecation import MiddlewareMixin

logger = logging.getLogger(__name__)


# =============================================================================
# SECURITY HEADERS MIDDLEWARE
# =============================================================================

class SecurityHeadersMiddleware(MiddlewareMixin):
    """
    Adds security headers to all responses.
    
    Implements OWASP security header recommendations.
    """
    
    def process_response(self, request: HttpRequest, response: HttpResponse) -> HttpResponse:
        # Content Security Policy
        response['Content-Security-Policy'] = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline'; "
            "style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data: https:; "
            "font-src 'self'; "
            "frame-ancestors 'none';"
        )
        
        # Prevent MIME type sniffing
        response['X-Content-Type-Options'] = 'nosniff'
        
        # Clickjacking protection
        response['X-Frame-Options'] = 'DENY'
        
        # XSS Protection (legacy, but still useful)
        response['X-XSS-Protection'] = '1; mode=block'
        
        # Referrer Policy
        response['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        
        # Permissions Policy
        response['Permissions-Policy'] = (
            'geolocation=(), microphone=(), camera=(), '
            'payment=(), usb=(), magnetometer=()'
        )
        
        # Remove server identification
        if 'Server' in response:
            del response['Server']
        
        return response


# =============================================================================
# REQUEST LOGGING MIDDLEWARE
# =============================================================================

class RequestLoggingMiddleware(MiddlewareMixin):
    """
    Logs API requests for audit purposes.
    
    IMPORTANT: This middleware is PHI-safe and does NOT log:
    - Request/response bodies
    - Authentication tokens
    - Personal health information
    - User-specific identifiers (only user ID for audit)
    """
    
    def process_request(self, request: HttpRequest) -> Optional[HttpResponse]:
        # Generate unique request ID
        request.request_id = str(uuid.uuid4())[:8]
        request.start_time = time.time()
        
        return None
    
    def process_response(self, request: HttpRequest, response: HttpResponse) -> HttpResponse:
        # Calculate request duration
        duration = 0
        if hasattr(request, 'start_time'):
            duration = int((time.time() - request.start_time) * 1000)
        
        # Get request ID
        request_id = getattr(request, 'request_id', 'unknown')
        
        # Get user ID (for audit, not PII)
        user_id = None
        if hasattr(request, 'user') and request.user.is_authenticated:
            user_id = request.user.id
        
        # Log request (PHI-safe)
        log_data = {
            'request_id': request_id,
            'method': request.method,
            'path': self._sanitize_path(request.path),
            'status': response.status_code,
            'duration_ms': duration,
            'user_id': user_id,
            'ip': self._get_client_ip(request),
        }
        
        # Only log for API endpoints
        if request.path.startswith('/api/'):
            if response.status_code >= 500:
                logger.error(f"Request failed: {log_data}")
            elif response.status_code >= 400:
                logger.warning(f"Request error: {log_data}")
            else:
                logger.info(f"Request: {log_data}")
        
        # Add request ID to response headers
        response['X-Request-ID'] = request_id
        
        return response
    
    def _sanitize_path(self, path: str) -> str:
        """Remove potential PII from URL path."""
        # Replace UUIDs with placeholder
        path = re.sub(
            r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}',
            '[UUID]',
            path,
            flags=re.IGNORECASE
        )
        # Replace numeric IDs with placeholder
        path = re.sub(r'/\d+/', '/[ID]/', path)
        return path
    
    def _get_client_ip(self, request: HttpRequest) -> str:
        """Get client IP address with proxy support."""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0].strip()
        else:
            ip = request.META.get('REMOTE_ADDR', '')
        return ip


# =============================================================================
# PHI LOG FILTER
# =============================================================================

class PHILogFilter(logging.Filter):
    """
    Logging filter to prevent PHI (Protected Health Information) from being logged.
    
    This is a critical HIPAA compliance control.
    """
    
    # Patterns that might contain PHI
    PHI_PATTERNS = [
        r'\b\d{3}-\d{2}-\d{4}\b',  # SSN
        r'\b\d{10,}\b',  # Long numbers (phone, account)
        r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',  # Email
        r'"password"\s*:\s*"[^"]*"',  # Password fields
        r'"token"\s*:\s*"[^"]*"',  # Token fields
        r'"api_key"\s*:\s*"[^"]*"',  # API keys
        r'"secret"\s*:\s*"[^"]*"',  # Secrets
    ]
    
    # Keywords to redact
    SENSITIVE_KEYWORDS = [
        'ssn', 'social_security', 'password', 'token', 'secret',
        'api_key', 'credit_card', 'diagnosis', 'medical_record'
    ]
    
    def filter(self, record: logging.LogRecord) -> bool:
        """Filter log records to remove PHI."""
        if hasattr(record, 'msg') and record.msg:
            record.msg = self._sanitize_message(str(record.msg))
        
        if hasattr(record, 'args') and record.args:
            record.args = tuple(
                self._sanitize_message(str(arg)) if isinstance(arg, str) else arg
                for arg in record.args
            )
        
        return True
    
    def _sanitize_message(self, message: str) -> str:
        """Remove potential PHI from log message."""
        # Redact patterns
        for pattern in self.PHI_PATTERNS:
            message = re.sub(pattern, '[REDACTED]', message, flags=re.IGNORECASE)
        
        # Redact sensitive keywords with their values
        for keyword in self.SENSITIVE_KEYWORDS:
            pattern = rf'"{keyword}"\s*:\s*"[^"]*"'
            message = re.sub(pattern, f'"{keyword}": "[REDACTED]"', message, flags=re.IGNORECASE)
        
        return message


# =============================================================================
# TENANT CONTEXT MIDDLEWARE (Future Multi-Tenancy)
# =============================================================================

class TenantContextMiddleware(MiddlewareMixin):
    """
    Middleware for future multi-tenancy support.
    
    Sets tenant context based on request headers or user association.
    Currently a placeholder for SaaS scaling.
    """
    
    def process_request(self, request: HttpRequest) -> Optional[HttpResponse]:
        # Get tenant from header (future use)
        tenant_header = request.META.get('HTTP_X_TENANT_ID')
        
        if tenant_header:
            request.tenant_id = tenant_header
        elif hasattr(request, 'user') and request.user.is_authenticated:
            # Get tenant from user (if tenant_id field exists)
            if hasattr(request.user, 'tenant_id'):
                request.tenant_id = request.user.tenant_id
            else:
                request.tenant_id = None
        else:
            request.tenant_id = None
        
        return None


# =============================================================================
# CORS ADDITIONAL HEADERS MIDDLEWARE
# =============================================================================

class CORSExtraHeadersMiddleware(MiddlewareMixin):
    """
    Adds additional CORS headers for the API.
    """
    
    def process_response(self, request: HttpRequest, response: HttpResponse) -> HttpResponse:
        # Expose custom headers to frontend
        response['Access-Control-Expose-Headers'] = (
            'X-Request-ID, X-RateLimit-Limit, X-RateLimit-Remaining, X-RateLimit-Reset'
        )
        
        return response
