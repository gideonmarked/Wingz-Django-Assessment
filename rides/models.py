"""
Models for the Ride Management API.

This module defines the core data models:
- User: Custom user model with role-based access
- Ride: Represents a ride with pickup/dropoff locations
- RideEvent: Events that occur during a ride
- APIToken: Custom token model for API authentication
"""

from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.utils import timezone
import secrets


class UserManager(BaseUserManager):
    """Custom manager for User model."""

    def create_user(self, email, password=None, **extra_fields):
        """Create and return a regular user."""
        if not email:
            raise ValueError('The Email field must be set')
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        """Create and return a superuser."""
        extra_fields.setdefault('role', 'admin')
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        return self.create_user(email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    """
    Custom User model as per requirements.
    
    Fields (all lowercase as per requirements):
    - id_user: Primary key (auto-generated)
    - role: User role ('admin', 'rider', 'driver')
    - first_name: User's first name
    - last_name: User's last name
    - email: User's email address (unique)
    - phone_number: User's phone number
    """

    ROLE_CHOICES = [
        ('admin', 'Admin'),
        ('rider', 'Rider'),
        ('driver', 'Driver'),
    ]

    id_user = models.AutoField(primary_key=True)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='rider')
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    phone_number = models.CharField(max_length=20, blank=True)
    
    # Required fields for Django auth
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    date_joined = models.DateTimeField(default=timezone.now)

    objects = UserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['first_name', 'last_name']

    class Meta:
        db_table = 'user'
        verbose_name = 'user'
        verbose_name_plural = 'users'

    def __str__(self):
        return f"{self.first_name} {self.last_name}"

    @property
    def is_admin(self):
        """Check if user has admin role."""
        return self.role == 'admin'


class Ride(models.Model):
    """
    Ride model as per requirements.
    
    Fields (all lowercase as per requirements):
    - id_ride: Primary key
    - status: Ride status ('en-route', 'pickup', 'dropoff')
    - id_rider: Foreign key to User (rider)
    - id_driver: Foreign key to User (driver)
    - pickup_latitude: Latitude of pickup location
    - pickup_longitude: Longitude of pickup location
    - dropoff_latitude: Latitude of dropoff location
    - dropoff_longitude: Longitude of dropoff location
    - pickup_time: Scheduled pickup time
    """

    STATUS_CHOICES = [
        ('en-route', 'En Route'),
        ('pickup', 'Pickup'),
        ('dropoff', 'Dropoff'),
    ]

    id_ride = models.AutoField(primary_key=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='en-route')
    id_rider = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='rides_as_rider',
        db_column='id_rider'
    )
    id_driver = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='rides_as_driver',
        db_column='id_driver'
    )
    pickup_latitude = models.FloatField()
    pickup_longitude = models.FloatField()
    dropoff_latitude = models.FloatField()
    dropoff_longitude = models.FloatField()
    pickup_time = models.DateTimeField()

    class Meta:
        db_table = 'ride'
        verbose_name = 'ride'
        verbose_name_plural = 'rides'
        indexes = [
            models.Index(fields=['status']),
            models.Index(fields=['pickup_time']),
            models.Index(fields=['pickup_latitude', 'pickup_longitude']),
        ]

    def __str__(self):
        return f"Ride {self.id_ride}: {self.status}"


class RideEvent(models.Model):
    """
    RideEvent model as per requirements.
    
    Fields (all lowercase as per requirements):
    - id_ride_event: Primary key
    - id_ride: Foreign key to Ride
    - description: Description of the event
    - created_at: Timestamp of when the event occurred
    """

    id_ride_event = models.AutoField(primary_key=True)
    id_ride = models.ForeignKey(
        Ride,
        on_delete=models.CASCADE,
        related_name='ride_events',
        db_column='id_ride'
    )
    description = models.CharField(max_length=255)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'ride_event'
        verbose_name = 'ride event'
        verbose_name_plural = 'ride events'
        indexes = [
            models.Index(fields=['created_at']),
            models.Index(fields=['id_ride', 'created_at']),
        ]

    def __str__(self):
        return f"Event {self.id_ride_event}: {self.description}"


class APIToken(models.Model):
    """
    Custom API Token model for authentication.
    
    Only admin users can create tokens. If a token already exists
    for a user, the existing token is returned.
    """

    key = models.CharField(max_length=64, primary_key=True)
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='api_token'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'api_token'
        verbose_name = 'API token'
        verbose_name_plural = 'API tokens'

    def save(self, *args, **kwargs):
        """Generate token key if not provided."""
        if not self.key:
            self.key = self.generate_key()
        return super().save(*args, **kwargs)

    @classmethod
    def generate_key(cls):
        """Generate a secure random token key."""
        return secrets.token_hex(32)

    def __str__(self):
        return f"Token for {self.user.email}"
