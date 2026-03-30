"""
MedHelp User Views
Authentication and profile management endpoints.
"""

import logging

from django.contrib.auth import get_user_model
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from rest_framework_simplejwt.tokens import RefreshToken
from drf_spectacular.utils import extend_schema, extend_schema_view

from apps.core.exceptions import create_success_response
from apps.core.throttling import AuthRateThrottle
from .serializers import (
    CustomTokenObtainPairSerializer,
    PasswordChangeSerializer,
    UserDetailSerializer,
    UserRegistrationSerializer,
    UserUpdateSerializer,
)

User = get_user_model()
logger = logging.getLogger(__name__)


# =============================================================================
# AUTHENTICATION VIEWS
# =============================================================================

@extend_schema_view(
    post=extend_schema(
        summary="Register a new user",
        description="Create a new user account with email and password.",
        tags=['Auth'],
        responses={201: UserDetailSerializer}
    )
)
class RegisterView(generics.CreateAPIView):
    """
    User registration endpoint.
    
    POST /api/auth/register
    
    Creates a new user account with:
    - Email (unique)
    - Password (validated for strength)
    - Name (optional)
    """
    
    serializer_class = UserRegistrationSerializer
    permission_classes = [permissions.AllowAny]
    throttle_classes = [AuthRateThrottle]
    
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        
        # Generate tokens for immediate login
        refresh = RefreshToken.for_user(user)
        
        response_data = {
            'user': UserDetailSerializer(user).data,
            'tokens': {
                'access': str(refresh.access_token),
                'refresh': str(refresh),
            }
        }
        
        logger.info(f"New user registered: {user.id}")
        
        return Response(
            {
                'success': True,
                'message': 'Registration successful.',
                'data': response_data,
            },
            status=status.HTTP_201_CREATED
        )


@extend_schema_view(
    post=extend_schema(
        summary="Login with email and password",
        description="Authenticate user and return JWT tokens.",
        tags=['Auth'],
    )
)
class LoginView(TokenObtainPairView):
    """
    User login endpoint.
    
    POST /api/auth/login
    
    Authenticates with email and password, returns:
    - Access token (short-lived)
    - Refresh token (long-lived, rotated on use)
    - User info
    """
    
    serializer_class = CustomTokenObtainPairSerializer
    throttle_classes = [AuthRateThrottle]
    
    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        
        if response.status_code == 200:
            logger.info(f"User logged in: {response.data.get('user', {}).get('id')}")
            
            return Response({
                'success': True,
                'message': 'Login successful.',
                'data': {
                    'user': response.data.get('user'),
                    'tokens': {
                        'access': response.data.get('access'),
                        'refresh': response.data.get('refresh'),
                    }
                }
            })
        
        return response


@extend_schema_view(
    post=extend_schema(
        summary="Refresh access token",
        description="Get a new access token using a refresh token.",
        tags=['Auth'],
    )
)
class RefreshTokenView(TokenRefreshView):
    """
    Token refresh endpoint.
    
    POST /api/auth/refresh
    
    Uses refresh token to get new access token.
    Refresh token is rotated and old one is blacklisted.
    """
    
    throttle_classes = [AuthRateThrottle]
    
    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        
        if response.status_code == 200:
            return Response({
                'success': True,
                'data': {
                    'tokens': {
                        'access': response.data.get('access'),
                        'refresh': response.data.get('refresh'),
                    }
                }
            })
        
        return response


@extend_schema(
    summary="Logout user",
    description="Blacklist the refresh token to logout.",
    tags=['Auth'],
)
class LogoutView(APIView):
    """
    User logout endpoint.
    
    POST /api/auth/logout
    
    Blacklists the refresh token to prevent further use.
    """
    
    permission_classes = [permissions.IsAuthenticated]
    
    def post(self, request):
        try:
            refresh_token = request.data.get('refresh')
            if refresh_token:
                token = RefreshToken(refresh_token)
                token.blacklist()
                logger.info(f"User logged out: {request.user.id}")
            
            return Response({
                'success': True,
                'message': 'Logout successful.'
            })
        except Exception as e:
            logger.warning(f"Logout error: {e}")
            return Response({
                'success': True,
                'message': 'Logout successful.'
            })


@extend_schema(
    summary="Change password",
    description="Change the current user's password.",
    tags=['Auth'],
)
class PasswordChangeView(APIView):
    """
    Password change endpoint.
    
    POST /api/auth/password/change
    
    Requires old password for verification.
    """
    
    permission_classes = [permissions.IsAuthenticated]
    throttle_classes = [AuthRateThrottle]
    
    def post(self, request):
        serializer = PasswordChangeSerializer(
            data=request.data,
            context={'request': request}
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        
        logger.info(f"Password changed for user: {request.user.id}")
        
        return Response({
            'success': True,
            'message': 'Password changed successfully.'
        })


# =============================================================================
# USER PROFILE VIEWS
# =============================================================================

@extend_schema_view(
    get=extend_schema(
        summary="Get current user profile",
        description="Returns the authenticated user's profile information.",
        tags=['Users'],
        responses={200: UserDetailSerializer}
    ),
    patch=extend_schema(
        summary="Update current user profile",
        description="Update the authenticated user's profile.",
        tags=['Users'],
        responses={200: UserDetailSerializer}
    ),
    put=extend_schema(
        summary="Update current user profile",
        description="Update the authenticated user's profile.",
        tags=['Users'],
        responses={200: UserDetailSerializer}
    ),
)
class CurrentUserView(generics.RetrieveUpdateAPIView):
    """
    Current user profile endpoint.
    
    GET /api/users/me - Get current user profile
    PATCH /api/users/me - Update current user profile
    """
    
    permission_classes = [permissions.IsAuthenticated]
    
    def get_object(self):
        return self.request.user
    
    def get_serializer_class(self):
        if self.request.method in ['PUT', 'PATCH']:
            return UserUpdateSerializer
        return UserDetailSerializer
    
    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return create_success_response(serializer.data)
    
    def update(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.update(instance, serializer.validated_data)
        
        # Refresh from DB to get updated profile
        instance.refresh_from_db()
        
        # Return full user data
        return create_success_response(
            UserDetailSerializer(instance).data,
            message='Profile updated successfully.'
        )
