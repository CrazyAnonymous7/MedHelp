"""
MedHelp User Serializers
Serializers for authentication and user profile operations.
"""

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import UserProfile

User = get_user_model()


# =============================================================================
# AUTHENTICATION SERIALIZERS
# =============================================================================

class UserRegistrationSerializer(serializers.ModelSerializer):
    """
    Serializer for user registration.
    
    Validates email uniqueness and password strength.
    """
    
    password = serializers.CharField(
        write_only=True,
        required=True,
        validators=[validate_password],
        style={'input_type': 'password'}
    )
    password_confirm = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'}
    )
    
    class Meta:
        model = User
        fields = ['email', 'name', 'password', 'password_confirm']
        extra_kwargs = {
            'email': {'required': True},
            'name': {'required': False},
        }
    
    def validate_email(self, value):
        """Validate email is unique (case-insensitive)."""
        email = value.lower()
        if User.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError(
                "A user with this email already exists."
            )
        return email
    
    def validate(self, attrs):
        """Validate passwords match."""
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError({
                'password_confirm': "Passwords do not match."
            })
        return attrs
    
    def create(self, validated_data):
        """Create user with hashed password."""
        validated_data.pop('password_confirm')
        password = validated_data.pop('password')
        
        user = User.objects.create_user(
            email=validated_data['email'],
            password=password,
            name=validated_data.get('name', '')
        )
        
        # Create user profile
        UserProfile.objects.create(user=user)
        
        return user


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    """
    Custom JWT token serializer with additional claims.
    """
    
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        
        # Add custom claims
        token['email'] = user.email
        token['name'] = user.get_full_name()
        token['is_verified'] = user.is_verified
        
        return token
    
    def validate(self, attrs):
        data = super().validate(attrs)
        
        # Add user info to response
        data['user'] = {
            'id': self.user.id,
            'email': self.user.email,
            'name': self.user.get_full_name(),
            'is_verified': self.user.is_verified,
        }
        
        return data


class PasswordChangeSerializer(serializers.Serializer):
    """
    Serializer for password change endpoint.
    """
    
    old_password = serializers.CharField(
        required=True,
        style={'input_type': 'password'}
    )
    new_password = serializers.CharField(
        required=True,
        validators=[validate_password],
        style={'input_type': 'password'}
    )
    new_password_confirm = serializers.CharField(
        required=True,
        style={'input_type': 'password'}
    )
    
    def validate_old_password(self, value):
        """Validate old password is correct."""
        user = self.context['request'].user
        if not user.check_password(value):
            raise serializers.ValidationError("Old password is incorrect.")
        return value
    
    def validate(self, attrs):
        """Validate new passwords match."""
        if attrs['new_password'] != attrs['new_password_confirm']:
            raise serializers.ValidationError({
                'new_password_confirm': "New passwords do not match."
            })
        return attrs
    
    def save(self):
        """Update user password."""
        user = self.context['request'].user
        user.set_password(self.validated_data['new_password'])
        user.save()
        return user


# =============================================================================
# USER PROFILE SERIALIZERS
# =============================================================================

class UserProfileSerializer(serializers.ModelSerializer):
    """
    Serializer for user profile data.
    """
    
    class Meta:
        model = UserProfile
        fields = [
            'notifications_enabled',
            'reports_uploaded',
            'analyses_generated',
            'questions_asked',
            'created_at',
            'updated_at',
        ]
        read_only_fields = [
            'reports_uploaded',
            'analyses_generated',
            'questions_asked',
            'created_at',
            'updated_at',
        ]


class UserSerializer(serializers.ModelSerializer):
    """
    Serializer for user data (read operations).
    """
    
    profile = UserProfileSerializer(read_only=True)
    
    class Meta:
        model = User
        fields = [
            'id',
            'email',
            'name',
            'is_active',
            'is_verified',
            'date_joined',
            'last_login',
            'profile',
        ]
        read_only_fields = [
            'id',
            'email',
            'is_active',
            'is_verified',
            'date_joined',
            'last_login',
        ]


class UserUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer for user profile updates.
    
    Only allows updating non-sensitive fields.
    """
    
    class Meta:
        model = User
        fields = ['name']
    
    def update(self, instance, validated_data):
        """Update user instance."""
        instance.name = validated_data.get('name', instance.name)
        instance.save(update_fields=['name', 'updated_at'])
        return instance


class UserDetailSerializer(serializers.ModelSerializer):
    """
    Detailed user serializer for the /me endpoint.
    """
    
    profile = UserProfileSerializer(read_only=True)
    
    class Meta:
        model = User
        fields = [
            'id',
            'email',
            'name',
            'is_active',
            'is_verified',
            'date_joined',
            'last_login',
            'updated_at',
            'profile',
        ]
        read_only_fields = fields
