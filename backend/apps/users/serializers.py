"""
MedHelp User Serializers
Serializers for authentication and user profile operations.
"""

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import UserProfile, UserRole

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
    role = serializers.ChoiceField(
        choices=UserRole.choices,
        default=UserRole.PATIENT,
        required=False,
    )
    
    class Meta:
        model = User
        fields = ['email', 'name', 'password', 'password_confirm', 'role']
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
        role = validated_data.pop('role', UserRole.PATIENT)
        
        user = User.objects.create_user(
            email=validated_data['email'],
            password=password,
            name=validated_data.get('name', ''),
            role=role,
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
        token['role'] = user.role
        
        return token
    
    def validate(self, attrs):
        data = super().validate(attrs)
        
        # Add user info to response
        data['user'] = {
            'id': self.user.id,
            'email': self.user.email,
            'name': self.user.get_full_name(),
            'is_verified': self.user.is_verified,
            'role': self.user.role,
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
            'address',
            'latitude',
            'longitude',
            'phone_number',
            'blood_group',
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
    
    def validate_latitude(self, value):
        if value is not None and (value < -90 or value > 90):
            raise serializers.ValidationError("Latitude must be between -90 and 90.")
        return value
    
    def validate_longitude(self, value):
        if value is not None and (value < -180 or value > 180):
            raise serializers.ValidationError("Longitude must be between -180 and 180.")
        return value

    def validate_phone_number(self, value):
        if value and (not value.isdigit() or len(value) != 10):
            raise serializers.ValidationError("Phone number must be exactly 10 digits.")
        return value

    def validate_blood_group(self, value):
        valid_values = {choice[0] for choice in UserProfile.BLOOD_GROUP_CHOICES if choice[0]}
        if value and value not in valid_values:
            raise serializers.ValidationError("Invalid blood group.")
        return value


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
            'role',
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
            'role',
        ]


class UserUpdateSerializer(serializers.Serializer):
    """
    Serializer for user profile updates.
    
    Handles both User fields (name) and UserProfile fields (address, lat, lng).
    """
    
    name = serializers.CharField(required=False, allow_blank=True)
    address = serializers.CharField(required=False, allow_blank=True)
    latitude = serializers.DecimalField(
        required=False, allow_null=True,
        max_digits=9, decimal_places=6,
    )
    longitude = serializers.DecimalField(
        required=False, allow_null=True,
        max_digits=10, decimal_places=6,
    )
    phone_number = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=10,
    )
    blood_group = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=3,
    )
    
    def validate_latitude(self, value):
        if value is not None and (value < -90 or value > 90):
            raise serializers.ValidationError("Latitude must be between -90 and 90.")
        return value
    
    def validate_longitude(self, value):
        if value is not None and (value < -180 or value > 180):
            raise serializers.ValidationError("Longitude must be between -180 and 180.")
        return value

    def validate_phone_number(self, value):
        if value and (not value.isdigit() or len(value) != 10):
            raise serializers.ValidationError("Phone number must be exactly 10 digits.")
        return value

    def validate_blood_group(self, value):
        valid_values = {choice[0] for choice in UserProfile.BLOOD_GROUP_CHOICES if choice[0]}
        if value and value not in valid_values:
            raise serializers.ValidationError("Invalid blood group.")
        return value
    
    def update(self, instance, validated_data):
        """Update user and profile fields."""
        # Update User fields
        if 'name' in validated_data:
            instance.name = validated_data['name']
            instance.save(update_fields=['name', 'updated_at'])
        
        # Update UserProfile fields
        profile_fields = {}
        for field in ('address', 'latitude', 'longitude', 'phone_number', 'blood_group'):
            if field in validated_data:
                profile_fields[field] = validated_data[field]
        
        if profile_fields:
            profile, _ = UserProfile.objects.get_or_create(user=instance)
            for key, val in profile_fields.items():
                setattr(profile, key, val)
            profile.save()
        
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
            'role',
            'is_active',
            'is_verified',
            'date_joined',
            'last_login',
            'updated_at',
            'profile',
        ]
        read_only_fields = fields
