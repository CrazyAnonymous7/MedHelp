"""
MedHelp Authentication Tests
"""

import pytest
from django.contrib.auth import get_user_model
from rest_framework import status

User = get_user_model()


@pytest.mark.django_db
class TestUserRegistration:
    """Tests for user registration."""
    
    def test_register_success(self, api_client):
        """Test successful user registration."""
        data = {
            'email': 'newuser@example.com',
            'password': 'SecurePassword123!',
            'password_confirm': 'SecurePassword123!',
            'name': 'New User',
        }
        
        response = api_client.post('/api/auth/register/', data)
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['success'] is True
        assert 'tokens' in response.data['data']
        assert User.objects.filter(email='newuser@example.com').exists()
    
    def test_register_duplicate_email(self, api_client, user):
        """Test registration with existing email."""
        data = {
            'email': user.email,
            'password': 'SecurePassword123!',
            'password_confirm': 'SecurePassword123!',
        }
        
        response = api_client.post('/api/auth/register/', data)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
    
    def test_register_password_mismatch(self, api_client):
        """Test registration with mismatched passwords."""
        data = {
            'email': 'test@example.com',
            'password': 'SecurePassword123!',
            'password_confirm': 'DifferentPassword!',
        }
        
        response = api_client.post('/api/auth/register/', data)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
    
    def test_register_weak_password(self, api_client):
        """Test registration with weak password."""
        data = {
            'email': 'test@example.com',
            'password': '123',
            'password_confirm': '123',
        }
        
        response = api_client.post('/api/auth/register/', data)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
class TestUserLogin:
    """Tests for user login."""
    
    def test_login_success(self, api_client, user, user_data):
        """Test successful login."""
        data = {
            'email': user_data['email'],
            'password': user_data['password'],
        }
        
        response = api_client.post('/api/auth/login/', data)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['success'] is True
        assert 'tokens' in response.data['data']
        assert 'access' in response.data['data']['tokens']
        assert 'refresh' in response.data['data']['tokens']
    
    def test_login_wrong_password(self, api_client, user, user_data):
        """Test login with wrong password."""
        data = {
            'email': user_data['email'],
            'password': 'WrongPassword123!',
        }
        
        response = api_client.post('/api/auth/login/', data)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    def test_login_nonexistent_user(self, api_client):
        """Test login with non-existent email."""
        data = {
            'email': 'nonexistent@example.com',
            'password': 'SomePassword123!',
        }
        
        response = api_client.post('/api/auth/login/', data)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestTokenRefresh:
    """Tests for token refresh."""
    
    def test_refresh_success(self, api_client, user):
        """Test successful token refresh."""
        from rest_framework_simplejwt.tokens import RefreshToken
        
        refresh = RefreshToken.for_user(user)
        
        response = api_client.post('/api/auth/refresh/', {
            'refresh': str(refresh),
        })
        
        assert response.status_code == status.HTTP_200_OK
        assert 'tokens' in response.data['data']
    
    def test_refresh_invalid_token(self, api_client):
        """Test refresh with invalid token."""
        response = api_client.post('/api/auth/refresh/', {
            'refresh': 'invalid-token',
        })
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestCurrentUser:
    """Tests for current user endpoint."""
    
    def test_get_current_user(self, authenticated_client, user):
        """Test getting current user profile."""
        response = authenticated_client.get('/api/users/me/')
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['data']['email'] == user.email
    
    def test_update_current_user(self, authenticated_client, user):
        """Test updating current user profile."""
        response = authenticated_client.patch('/api/users/me/', {
            'name': 'Updated Name',
        })
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['data']['name'] == 'Updated Name'

    def test_update_current_user_phone_success(self, authenticated_client):
        """Test updating phone number with valid 10-digit input."""
        response = authenticated_client.patch('/api/users/me/', {
            'phone_number': '9812345678',
        })

        assert response.status_code == status.HTTP_200_OK
        assert response.data['data']['profile']['phone_number'] == '9812345678'

    def test_update_current_user_phone_invalid(self, authenticated_client):
        """Test updating phone number with invalid input."""
        response = authenticated_client.patch('/api/users/me/', {
            'phone_number': '12345abc',
        })

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'phone_number' in response.data.get('details', {})

    def test_update_current_user_blood_group_success(self, authenticated_client):
        """Test updating blood group with valid option."""
        response = authenticated_client.patch('/api/users/me/', {
            'blood_group': 'O+',
        })

        assert response.status_code == status.HTTP_200_OK
        assert response.data['data']['profile']['blood_group'] == 'O+'

    def test_update_current_user_blood_group_invalid(self, authenticated_client):
        """Test updating blood group with invalid option."""
        response = authenticated_client.patch('/api/users/me/', {
            'blood_group': 'X',
        })

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'blood_group' in response.data.get('details', {})
    
    def test_get_current_user_unauthenticated(self, api_client):
        """Test accessing profile without authentication."""
        response = api_client.get('/api/users/me/')
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
