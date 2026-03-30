"""
MedHelp Object-Level Permissions
Ensures users can only access their own resources.
Extended with role-based permissions for doctor support.
"""

from rest_framework import permissions


class IsOwner(permissions.BasePermission):
    """
    Object-level permission to only allow owners of an object to access it.
    
    Assumes the model instance has a `user` attribute.
    """
    
    message = 'You do not have permission to access this resource.'
    
    def has_object_permission(self, request, view, obj):
        # Check if object has user attribute
        if hasattr(obj, 'user'):
            return obj.user == request.user
        elif hasattr(obj, 'owner'):
            return obj.owner == request.user
        return False


class IsOwnerOrReadOnly(permissions.BasePermission):
    """
    Object-level permission to allow owners to edit, but allow read-only for others.
    """
    
    def has_object_permission(self, request, view, obj):
        # Read permissions for any request
        if request.method in permissions.SAFE_METHODS:
            return True
            
        # Write permissions only for the owner
        if hasattr(obj, 'user'):
            return obj.user == request.user
        elif hasattr(obj, 'owner'):
            return obj.owner == request.user
        return False


class IsReportOwner(permissions.BasePermission):
    """
    Specific permission for X-ray reports.
    Ensures users can only access their own medical reports.
    
    This is a critical security control for HIPAA compliance.
    """
    
    message = 'You do not have permission to access this medical report.'
    
    def has_permission(self, request, view):
        # User must be authenticated
        return request.user and request.user.is_authenticated
    
    def has_object_permission(self, request, view, obj):
        # Report must belong to the requesting user
        return obj.user == request.user


class IsReportOwnerOrAssignedDoctor(permissions.BasePermission):
    """
    Allow report owner (patient) OR assigned doctor to access the report.
    """
    
    message = 'You do not have permission to access this medical report.'
    
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated
    
    def has_object_permission(self, request, view, obj):
        # Patient owns the report
        if obj.user == request.user:
            return True
        # Doctor is assigned to this report
        if hasattr(request.user, 'role') and request.user.role == 'doctor':
            if obj.referred_doctor == request.user:
                return True
        return False


class IsDoctor(permissions.BasePermission):
    """Only allow authenticated doctors."""
    
    message = 'This action is restricted to doctors.'
    
    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and hasattr(request.user, 'role')
            and request.user.role == 'doctor'
        )


class IsPatient(permissions.BasePermission):
    """Only allow authenticated patients."""
    
    message = 'This action is restricted to patients.'
    
    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and hasattr(request.user, 'role')
            and request.user.role == 'patient'
        )


class IsAnalysisOwner(permissions.BasePermission):
    """
    Permission for AI analysis results.
    Users can only access analyses of their own reports.
    """
    
    message = 'You do not have permission to access this analysis.'
    
    def has_object_permission(self, request, view, obj):
        # Analysis belongs to a report, check report ownership
        if hasattr(obj, 'report'):
            return obj.report.user == request.user
        return False


class IsQuestionOwner(permissions.BasePermission):
    """
    Permission for AI Q&A.
    Users can only access questions about their own reports.
    """
    
    message = 'You do not have permission to access this question.'
    
    def has_object_permission(self, request, view, obj):
        # Question belongs to a report, check report ownership
        if hasattr(obj, 'report'):
            return obj.report.user == request.user
        return False


class IsSuperUser(permissions.BasePermission):
    """
    Allows access only to superusers.
    """
    
    def has_permission(self, request, view):
        return request.user and request.user.is_superuser


class IsStaffUser(permissions.BasePermission):
    """
    Allows access only to staff users.
    """
    
    def has_permission(self, request, view):
        return request.user and request.user.is_staff


class AllowAny(permissions.BasePermission):
    """
    Explicitly allow any access (for documentation purposes).
    """
    
    def has_permission(self, request, view):
        return True


# =============================================================================
# PERMISSION MIXINS
# =============================================================================

class OwnershipMixin:
    """
    Mixin for views that need ownership filtering.
    
    Automatically filters querysets to only return objects owned by the user.
    """
    
    def get_queryset(self):
        qs = super().get_queryset()
        if self.request.user.is_authenticated:
            # Filter by user ownership
            if hasattr(qs.model, 'user'):
                return qs.filter(user=self.request.user)
            elif hasattr(qs.model, 'owner'):
                return qs.filter(owner=self.request.user)
        return qs.none()


class ReportOwnershipMixin:
    """
    Mixin for views related to reports.
    
    Ensures all queries are scoped to the authenticated user's reports.
    """
    
    def get_queryset(self):
        qs = super().get_queryset()
        if self.request.user.is_authenticated:
            return qs.filter(user=self.request.user)
        return qs.none()
    
    def perform_create(self, serializer):
        """Automatically set the user when creating a report."""
        serializer.save(user=self.request.user)
