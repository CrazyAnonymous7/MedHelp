"""
Authentication URLs
"""

from django.urls import path

from apps.users.views import (
    LoginView,
    LogoutView,
    PasswordChangeView,
    RefreshTokenView,
    RegisterView,
)

app_name = 'auth'

urlpatterns = [
    path('register/', RegisterView.as_view(), name='register'),
    path('login/', LoginView.as_view(), name='login'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('refresh/', RefreshTokenView.as_view(), name='token_refresh'),
    path('password/change/', PasswordChangeView.as_view(), name='password_change'),
]
