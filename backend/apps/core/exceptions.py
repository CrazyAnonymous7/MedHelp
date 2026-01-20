"""
MedHelp Global Exception Handler
Provides consistent error response format across the application.

Response Format:
{
    "success": false,
    "error_code": "ERROR_CODE",
    "message": "Human-readable error message",
    "details": {}  // Optional additional context
}
"""

import logging
from typing import Any, Dict, Optional

from django.core.exceptions import PermissionDenied, ValidationError as DjangoValidationError
from django.http import Http404
from rest_framework import status
from rest_framework.exceptions import (
    APIException,
    AuthenticationFailed,
    NotAuthenticated,
    NotFound,
    PermissionDenied as DRFPermissionDenied,
    Throttled,
    ValidationError,
)
from rest_framework.response import Response
from rest_framework.views import exception_handler

logger = logging.getLogger(__name__)


# =============================================================================
# ERROR CODE DEFINITIONS
# =============================================================================

class ErrorCodes:
    """Standardized error codes for the API."""
    
    # Authentication & Authorization
    AUTHENTICATION_FAILED = 'AUTHENTICATION_FAILED'
    NOT_AUTHENTICATED = 'NOT_AUTHENTICATED'
    PERMISSION_DENIED = 'PERMISSION_DENIED'
    TOKEN_EXPIRED = 'TOKEN_EXPIRED'
    TOKEN_INVALID = 'TOKEN_INVALID'
    
    # Validation
    VALIDATION_ERROR = 'VALIDATION_ERROR'
    INVALID_INPUT = 'INVALID_INPUT'
    MISSING_FIELD = 'MISSING_FIELD'
    
    # Resources
    NOT_FOUND = 'NOT_FOUND'
    REPORT_NOT_FOUND = 'REPORT_NOT_FOUND'
    USER_NOT_FOUND = 'USER_NOT_FOUND'
    
    # File Operations
    FILE_UPLOAD_ERROR = 'FILE_UPLOAD_ERROR'
    FILE_TOO_LARGE = 'FILE_TOO_LARGE'
    INVALID_FILE_TYPE = 'INVALID_FILE_TYPE'
    FILE_PROCESSING_ERROR = 'FILE_PROCESSING_ERROR'
    
    # AI Operations
    AI_SERVICE_ERROR = 'AI_SERVICE_ERROR'
    AI_QUOTA_EXCEEDED = 'AI_QUOTA_EXCEEDED'
    AI_CONTENT_BLOCKED = 'AI_CONTENT_BLOCKED'
    AI_TIMEOUT = 'AI_TIMEOUT'
    ANALYSIS_FAILED = 'ANALYSIS_FAILED'
    
    # Reports
    INVALID_REPORT = 'INVALID_REPORT'
    REPORT_PROCESSING = 'REPORT_PROCESSING'
    REPORT_FAILED = 'REPORT_FAILED'
    
    # Rate Limiting
    RATE_LIMIT_EXCEEDED = 'RATE_LIMIT_EXCEEDED'
    
    # Server Errors
    INTERNAL_ERROR = 'INTERNAL_ERROR'
    SERVICE_UNAVAILABLE = 'SERVICE_UNAVAILABLE'
    DATABASE_ERROR = 'DATABASE_ERROR'


# =============================================================================
# CUSTOM EXCEPTIONS
# =============================================================================

class MedHelpException(APIException):
    """Base exception for MedHelp API errors."""
    
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = 'An error occurred.'
    default_code = ErrorCodes.INTERNAL_ERROR
    
    def __init__(
        self,
        detail: Optional[str] = None,
        code: Optional[str] = None,
        status_code: Optional[int] = None,
        extra: Optional[Dict[str, Any]] = None
    ):
        if detail is not None:
            self.detail = detail
        else:
            self.detail = self.default_detail
            
        if code is not None:
            self.code = code
        else:
            self.code = self.default_code
            
        if status_code is not None:
            self.status_code = status_code
            
        self.extra = extra or {}
        
        super().__init__(detail=self.detail, code=self.code)


class ReportNotFoundError(MedHelpException):
    """Raised when a report is not found."""
    status_code = status.HTTP_404_NOT_FOUND
    default_detail = 'The requested report was not found.'
    default_code = ErrorCodes.REPORT_NOT_FOUND


class InvalidReportError(MedHelpException):
    """Raised when a report cannot be processed."""
    status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
    default_detail = 'The uploaded report could not be processed.'
    default_code = ErrorCodes.INVALID_REPORT


class AIServiceError(MedHelpException):
    """Raised when AI service encounters an error."""
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    default_detail = 'AI service temporarily unavailable.'
    default_code = ErrorCodes.AI_SERVICE_ERROR


class AIQuotaExceededError(MedHelpException):
    """Raised when AI quota is exceeded."""
    status_code = status.HTTP_429_TOO_MANY_REQUESTS
    default_detail = 'AI service quota exceeded. Please try again later.'
    default_code = ErrorCodes.AI_QUOTA_EXCEEDED


class FileUploadError(MedHelpException):
    """Raised when file upload fails."""
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = 'File upload failed.'
    default_code = ErrorCodes.FILE_UPLOAD_ERROR


class FileTooLargeError(MedHelpException):
    """Raised when uploaded file exceeds size limit."""
    status_code = status.HTTP_413_REQUEST_ENTITY_TOO_LARGE
    default_detail = 'The uploaded file exceeds the maximum allowed size.'
    default_code = ErrorCodes.FILE_TOO_LARGE


class InvalidFileTypeError(MedHelpException):
    """Raised when file type is not supported."""
    status_code = status.HTTP_415_UNSUPPORTED_MEDIA_TYPE
    default_detail = 'The file type is not supported.'
    default_code = ErrorCodes.INVALID_FILE_TYPE


class AnalysisFailedError(MedHelpException):
    """Raised when AI analysis fails."""
    status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
    default_detail = 'Failed to analyze the report.'
    default_code = ErrorCodes.ANALYSIS_FAILED


# =============================================================================
# EXCEPTION HANDLER
# =============================================================================

def custom_exception_handler(exc: Exception, context: Dict[str, Any]) -> Optional[Response]:
    """
    Custom exception handler for consistent error responses.
    
    All errors are returned in the format:
    {
        "success": false,
        "error_code": "ERROR_CODE",
        "message": "Human-readable error message",
        "details": {}
    }
    """
    # Get the standard DRF response first
    response = exception_handler(exc, context)
    
    # Initialize response data
    error_data = {
        'success': False,
        'error_code': ErrorCodes.INTERNAL_ERROR,
        'message': 'An unexpected error occurred.',
        'details': {},
    }
    
    if response is not None:
        # Handle DRF exceptions
        if isinstance(exc, MedHelpException):
            error_data['error_code'] = exc.code
            error_data['message'] = str(exc.detail)
            error_data['details'] = exc.extra
            
        elif isinstance(exc, ValidationError):
            error_data['error_code'] = ErrorCodes.VALIDATION_ERROR
            error_data['message'] = 'Validation failed.'
            error_data['details'] = exc.detail if isinstance(exc.detail, dict) else {'errors': exc.detail}
            
        elif isinstance(exc, AuthenticationFailed):
            error_data['error_code'] = ErrorCodes.AUTHENTICATION_FAILED
            error_data['message'] = str(exc.detail)
            
        elif isinstance(exc, NotAuthenticated):
            error_data['error_code'] = ErrorCodes.NOT_AUTHENTICATED
            error_data['message'] = 'Authentication credentials were not provided.'
            
        elif isinstance(exc, (DRFPermissionDenied, PermissionDenied)):
            error_data['error_code'] = ErrorCodes.PERMISSION_DENIED
            error_data['message'] = 'You do not have permission to perform this action.'
            
        elif isinstance(exc, (NotFound, Http404)):
            error_data['error_code'] = ErrorCodes.NOT_FOUND
            error_data['message'] = 'The requested resource was not found.'
            
        elif isinstance(exc, Throttled):
            error_data['error_code'] = ErrorCodes.RATE_LIMIT_EXCEEDED
            error_data['message'] = f'Request limit exceeded. Try again in {exc.wait} seconds.'
            error_data['details'] = {'retry_after': exc.wait}
            
        else:
            # Generic API exception
            error_data['message'] = str(exc.detail) if hasattr(exc, 'detail') else str(exc)
        
        response.data = error_data
        
    else:
        # Handle non-DRF exceptions
        if isinstance(exc, DjangoValidationError):
            error_data['error_code'] = ErrorCodes.VALIDATION_ERROR
            error_data['message'] = 'Validation failed.'
            error_data['details'] = {'errors': exc.messages if hasattr(exc, 'messages') else [str(exc)]}
            response = Response(error_data, status=status.HTTP_400_BAD_REQUEST)
            
        elif isinstance(exc, Http404):
            error_data['error_code'] = ErrorCodes.NOT_FOUND
            error_data['message'] = 'The requested resource was not found.'
            response = Response(error_data, status=status.HTTP_404_NOT_FOUND)
            
        elif isinstance(exc, PermissionDenied):
            error_data['error_code'] = ErrorCodes.PERMISSION_DENIED
            error_data['message'] = 'You do not have permission to perform this action.'
            response = Response(error_data, status=status.HTTP_403_FORBIDDEN)
            
        else:
            # Log unexpected exceptions (without PHI)
            logger.exception(
                f"Unhandled exception in {context.get('view', 'unknown')}: {type(exc).__name__}"
            )
            error_data['message'] = 'An internal server error occurred.'
            response = Response(error_data, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    return response


# =============================================================================
# UTILITY FUNCTIONS
# =============================================================================

def create_error_response(
    error_code: str,
    message: str,
    status_code: int = status.HTTP_400_BAD_REQUEST,
    details: Optional[Dict[str, Any]] = None
) -> Response:
    """
    Create a standardized error response.
    
    Args:
        error_code: One of the ErrorCodes constants
        message: Human-readable error message
        status_code: HTTP status code
        details: Optional additional context
        
    Returns:
        DRF Response with error data
    """
    return Response(
        {
            'success': False,
            'error_code': error_code,
            'message': message,
            'details': details or {},
        },
        status=status_code
    )


def create_success_response(
    data: Any,
    message: Optional[str] = None,
    status_code: int = status.HTTP_200_OK
) -> Response:
    """
    Create a standardized success response.
    
    Args:
        data: Response data
        message: Optional success message
        status_code: HTTP status code
        
    Returns:
        DRF Response with success data
    """
    response_data = {
        'success': True,
        'data': data,
    }
    if message:
        response_data['message'] = message
        
    return Response(response_data, status=status_code)
