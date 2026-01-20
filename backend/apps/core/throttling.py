"""
MedHelp Rate Limiting (Throttling)
Custom throttle classes for authentication, file upload, and AI endpoints.
"""

from rest_framework.throttling import SimpleRateThrottle


class AuthRateThrottle(SimpleRateThrottle):
    """
    Rate limiting for authentication endpoints.
    
    Protects against brute force attacks on login/register endpoints.
    Uses IP address as the identifier for unauthenticated requests.
    """
    
    scope = 'auth'
    
    def get_cache_key(self, request, view):
        # Use IP address for rate limiting auth endpoints
        ident = self.get_ident(request)
        return self.cache_format % {
            'scope': self.scope,
            'ident': ident
        }


class UploadRateThrottle(SimpleRateThrottle):
    """
    Rate limiting for file upload endpoints.
    
    Prevents abuse of storage and processing resources.
    Uses authenticated user ID or IP for anonymous.
    """
    
    scope = 'upload'
    
    def get_cache_key(self, request, view):
        if request.user and request.user.is_authenticated:
            ident = request.user.pk
        else:
            ident = self.get_ident(request)
        
        return self.cache_format % {
            'scope': self.scope,
            'ident': ident
        }


class AIRateThrottle(SimpleRateThrottle):
    """
    Rate limiting for AI analysis and Q&A endpoints.
    
    Protects against excessive AI API usage (cost control).
    Uses authenticated user ID.
    """
    
    scope = 'ai'
    
    def get_cache_key(self, request, view):
        if request.user and request.user.is_authenticated:
            ident = request.user.pk
        else:
            # AI endpoints should require authentication
            # but fallback to IP if somehow reached unauthenticated
            ident = self.get_ident(request)
        
        return self.cache_format % {
            'scope': self.scope,
            'ident': ident
        }


class BurstRateThrottle(SimpleRateThrottle):
    """
    Burst rate limiting for short-term request spikes.
    
    Allows a higher rate for short bursts but prevents sustained abuse.
    """
    
    scope = 'burst'
    rate = '60/min'
    
    def get_cache_key(self, request, view):
        if request.user and request.user.is_authenticated:
            ident = request.user.pk
        else:
            ident = self.get_ident(request)
        
        return self.cache_format % {
            'scope': self.scope,
            'ident': ident
        }


class SustainedRateThrottle(SimpleRateThrottle):
    """
    Sustained rate limiting for overall daily usage.
    """
    
    scope = 'sustained'
    rate = '1000/day'
    
    def get_cache_key(self, request, view):
        if request.user and request.user.is_authenticated:
            ident = request.user.pk
        else:
            ident = self.get_ident(request)
        
        return self.cache_format % {
            'scope': self.scope,
            'ident': ident
        }


class ReportDownloadThrottle(SimpleRateThrottle):
    """
    Rate limiting for report download endpoints.
    
    Prevents excessive PDF generation which is resource-intensive.
    """
    
    scope = 'download'
    rate = '30/hour'
    
    def get_cache_key(self, request, view):
        if request.user and request.user.is_authenticated:
            ident = request.user.pk
        else:
            ident = self.get_ident(request)
        
        return self.cache_format % {
            'scope': self.scope,
            'ident': ident
        }


# =============================================================================
# SCOPE-BASED THROTTLE SELECTION
# =============================================================================

def get_throttle_classes_for_view(view_name: str) -> list:
    """
    Get appropriate throttle classes based on view type.
    
    Args:
        view_name: Name of the view (e.g., 'login', 'upload', 'analyze')
        
    Returns:
        List of throttle classes to apply
    """
    throttle_map = {
        'login': [AuthRateThrottle],
        'register': [AuthRateThrottle],
        'refresh': [AuthRateThrottle],
        'upload': [UploadRateThrottle, BurstRateThrottle],
        'analyze': [AIRateThrottle],
        'ask': [AIRateThrottle],
        'download': [ReportDownloadThrottle],
    }
    
    return throttle_map.get(view_name, [BurstRateThrottle, SustainedRateThrottle])
