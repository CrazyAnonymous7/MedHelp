"""
MedHelp Users Admin Configuration
"""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.translation import gettext_lazy as _

from .models import User, UserProfile


class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False
    verbose_name_plural = 'Profile'
    fk_name = 'user'


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """
    Custom admin for User model.
    """
    
    inlines = [UserProfileInline]
    
    list_display = [
        'email',
        'name',
        'role',
        'is_active',
        'is_verified',
        'is_staff',
        'date_joined',
    ]
    
    list_filter = [
        'role',
        'is_active',
        'is_verified',
        'is_staff',
        'is_superuser',
        'date_joined',
    ]
    
    search_fields = ['email', 'name']
    ordering = ['-date_joined']
    
    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        (_('Personal info'), {'fields': ('name', 'role')}),
        (_('Permissions'), {
            'fields': ('is_active', 'is_verified', 'is_staff', 'is_superuser', 'groups', 'user_permissions'),
        }),
        (_('Multi-tenancy'), {'fields': ('tenant_id',)}),
        (_('Important dates'), {'fields': ('last_login', 'date_joined')}),
    )
    
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'password1', 'password2', 'name', 'role', 'is_active', 'is_staff'),
        }),
    )
    
    readonly_fields = ['date_joined', 'last_login']


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    """
    Admin for UserProfile model.
    """
    
    list_display = [
        'user',
        'address',
        'notifications_enabled',
        'reports_uploaded',
        'analyses_generated',
        'questions_asked',
        'created_at',
    ]
    
    list_filter = ['notifications_enabled', 'created_at']
    search_fields = ['user__email', 'user__name', 'address']
    readonly_fields = ['created_at', 'updated_at']
