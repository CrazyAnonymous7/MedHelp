"""
User Profile URLs
"""

from django.urls import path

from apps.users.views import CurrentUserView

app_name = 'users'

urlpatterns = [
    path('me/', CurrentUserView.as_view(), name='current_user'),
]
