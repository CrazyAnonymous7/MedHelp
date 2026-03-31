"""
MedHelp User Models
Custom user model with email-based authentication.
"""

from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.core.validators import MinValueValidator, MaxValueValidator, RegexValidator
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class UserRole(models.TextChoices):
    PATIENT = 'patient', _('Patient')
    DOCTOR = 'doctor', _('Doctor')


class UserManager(BaseUserManager):
    """
    Custom user manager for email-based authentication.
    """
    
    def create_user(self, email, password=None, **extra_fields):
        """
        Create and save a regular user with the given email and password.
        """
        if not email:
            raise ValueError(_('The Email field must be set'))
        
        email = self.normalize_email(email)
        extra_fields.setdefault('role', UserRole.PATIENT)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user
    
    def create_superuser(self, email, password=None, **extra_fields):
        """
        Create and save a superuser with the given email and password.
        """
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)
        
        if extra_fields.get('is_staff') is not True:
            raise ValueError(_('Superuser must have is_staff=True.'))
        if extra_fields.get('is_superuser') is not True:
            raise ValueError(_('Superuser must have is_superuser=True.'))
        
        return self.create_user(email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    """
    Custom User model for MedHelp.
    
    Uses email as the unique identifier instead of username.
    Designed for HIPAA compliance with minimal PII storage.
    """
    
    # Core fields
    email = models.EmailField(
        _('email address'),
        unique=True,
        db_index=True,
        help_text=_('Required. A valid email address.')
    )
    
    name = models.CharField(
        _('full name'),
        max_length=255,
        blank=True,
        help_text=_('User\'s full name.')
    )
    
    role = models.CharField(
        _('role'),
        max_length=10,
        choices=UserRole.choices,
        default=UserRole.PATIENT,
        db_index=True,
        help_text=_('User role: patient or doctor.')
    )
    
    # Status fields
    is_active = models.BooleanField(
        _('active'),
        default=True,
        help_text=_(
            'Designates whether this user should be treated as active. '
            'Unselect this instead of deleting accounts.'
        )
    )
    
    is_staff = models.BooleanField(
        _('staff status'),
        default=False,
        help_text=_('Designates whether the user can log into admin site.')
    )
    
    is_verified = models.BooleanField(
        _('email verified'),
        default=False,
        help_text=_('Designates whether the user has verified their email.')
    )
    
    # Multi-tenancy support (for future SaaS scaling)
    tenant_id = models.CharField(
        _('tenant ID'),
        max_length=64,
        blank=True,
        null=True,
        db_index=True,
        help_text=_('Tenant identifier for multi-tenancy support.')
    )
    
    # Timestamps
    date_joined = models.DateTimeField(
        _('date joined'),
        default=timezone.now
    )
    
    last_login = models.DateTimeField(
        _('last login'),
        blank=True,
        null=True
    )
    
    updated_at = models.DateTimeField(
        _('last updated'),
        auto_now=True
    )
    
    # Manager
    objects = UserManager()
    
    # Auth configuration
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []  # Email is already required as USERNAME_FIELD
    
    class Meta:
        verbose_name = _('user')
        verbose_name_plural = _('users')
        ordering = ['-date_joined']
        indexes = [
            models.Index(fields=['email']),
            models.Index(fields=['tenant_id']),
            models.Index(fields=['is_active', 'is_verified']),
            models.Index(fields=['role']),
        ]
    
    def __str__(self):
        return self.email
    
    def get_full_name(self):
        """Return the user's full name or email if name is not set."""
        return self.name or self.email
    
    def get_short_name(self):
        """Return the first part of the name or email."""
        if self.name:
            return self.name.split()[0]
        return self.email.split('@')[0]
    
    @property
    def is_email_verified(self):
        """Alias for is_verified for clarity."""
        return self.is_verified
    
    @property
    def is_doctor(self):
        return self.role == UserRole.DOCTOR
    
    @property
    def is_patient(self):
        return self.role == UserRole.PATIENT


class UserProfile(models.Model):
    """
    Extended user profile for additional non-sensitive information.
    
    Separated from User model to minimize core user table size
    and allow flexible extension.
    """

    BLOOD_GROUP_CHOICES = [
        ('', _('Not set')),
        ('A+', 'A+'),
        ('A-', 'A-'),
        ('B+', 'B+'),
        ('B-', 'B-'),
        ('AB+', 'AB+'),
        ('AB-', 'AB-'),
        ('O+', 'O+'),
        ('O-', 'O-'),
    ]
    
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='profile'
    )
    
    # Location fields
    address = models.CharField(
        _('address'),
        max_length=500,
        blank=True,
        default='',
        help_text=_('Human-readable address.')
    )
    latitude = models.DecimalField(
        _('latitude'),
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
        validators=[MinValueValidator(-90), MaxValueValidator(90)],
        help_text=_('Latitude (-90 to 90).')
    )
    longitude = models.DecimalField(
        _('longitude'),
        max_digits=10,
        decimal_places=6,
        null=True,
        blank=True,
        validators=[MinValueValidator(-180), MaxValueValidator(180)],
        help_text=_('Longitude (-180 to 180).')
    )
    phone_number = models.CharField(
        _('phone number'),
        max_length=10,
        blank=True,
        default='',
        validators=[
            RegexValidator(
                regex=r'^\d{10}$',
                message='Phone number must be exactly 10 digits.',
            ),
        ],
        help_text=_('10-digit phone number (numbers only).')
    )
    blood_group = models.CharField(
        _('blood group'),
        max_length=3,
        blank=True,
        default='',
        choices=BLOOD_GROUP_CHOICES,
        help_text=_('Blood group (A+, A-, B+, B-, AB+, AB-, O+, O-).')
    )
    
    # Preferences
    notifications_enabled = models.BooleanField(
        default=True,
        help_text=_('Whether to receive email notifications.')
    )
    
    # Usage tracking (non-PII)
    reports_uploaded = models.PositiveIntegerField(default=0)
    analyses_generated = models.PositiveIntegerField(default=0)
    questions_asked = models.PositiveIntegerField(default=0)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = _('user profile')
        verbose_name_plural = _('user profiles')
    
    def __str__(self):
        return f"Profile for {self.user.email}"
    
    def increment_reports(self):
        """Increment report upload counter."""
        self.reports_uploaded += 1
        self.save(update_fields=['reports_uploaded', 'updated_at'])
    
    def increment_analyses(self):
        """Increment analysis counter."""
        self.analyses_generated += 1
        self.save(update_fields=['analyses_generated', 'updated_at'])
    
    def increment_questions(self):
        """Increment questions counter."""
        self.questions_asked += 1
        self.save(update_fields=['questions_asked', 'updated_at'])
