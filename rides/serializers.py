"""
Serializers for the Ride Management API.

This module implements serializers for all models with optimized
data retrieval and JSON serialization/deserialization.
"""

from rest_framework import serializers
from django.utils import timezone
from datetime import timedelta
from .models import User, Ride, RideEvent, APIToken


class UserSerializer(serializers.ModelSerializer):
    """
    Serializer for the User model.
    
    All field names are lowercase as per requirements.
    """

    class Meta:
        model = User
        fields = [
            'id_user',
            'role',
            'first_name',
            'last_name',
            'email',
            'phone_number',
        ]
        read_only_fields = ['id_user']


class UserCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating new users with password.
    """

    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = [
            'id_user',
            'role',
            'first_name',
            'last_name',
            'email',
            'phone_number',
            'password',
        ]
        read_only_fields = ['id_user']

    def create(self, validated_data):
        """Create user with hashed password."""
        password = validated_data.pop('password')
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        return user


class RideEventSerializer(serializers.ModelSerializer):
    """
    Serializer for the RideEvent model.
    
    All field names are lowercase as per requirements.
    """

    class Meta:
        model = RideEvent
        fields = [
            'id_ride_event',
            'id_ride',
            'description',
            'created_at',
        ]
        read_only_fields = ['id_ride_event', 'created_at']


class RideSerializer(serializers.ModelSerializer):
    """
    Serializer for the Ride model with nested rider and driver.
    
    Includes:
    - Related User objects for rider and driver
    - todays_ride_events: Only events from the last 24 hours
    - distance_to_pickup: Calculated distance when GPS position provided
    
    All field names are lowercase as per requirements.
    """

    id_rider = UserSerializer(read_only=True)
    id_driver = UserSerializer(read_only=True)
    todays_ride_events = RideEventSerializer(many=True, read_only=True)
    distance_to_pickup = serializers.FloatField(read_only=True, required=False)

    class Meta:
        model = Ride
        fields = [
            'id_ride',
            'status',
            'id_rider',
            'id_driver',
            'pickup_latitude',
            'pickup_longitude',
            'dropoff_latitude',
            'dropoff_longitude',
            'pickup_time',
            'todays_ride_events',
            'distance_to_pickup',
        ]
        read_only_fields = ['id_ride']


class RideCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating/updating Rides.
    
    Accepts rider and driver IDs instead of nested objects.
    """

    id_rider = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(),
        source='id_rider_id'
    )
    id_driver = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(),
        source='id_driver_id'
    )

    class Meta:
        model = Ride
        fields = [
            'id_ride',
            'status',
            'id_rider',
            'id_driver',
            'pickup_latitude',
            'pickup_longitude',
            'dropoff_latitude',
            'dropoff_longitude',
            'pickup_time',
        ]
        read_only_fields = ['id_ride']

    def create(self, validated_data):
        """Create a new ride with the provided data."""
        # Handle the source mapping
        rider_id = validated_data.pop('id_rider_id', None)
        driver_id = validated_data.pop('id_driver_id', None)
        
        ride = Ride.objects.create(
            id_rider_id=rider_id.id_user if rider_id else None,
            id_driver_id=driver_id.id_user if driver_id else None,
            **validated_data
        )
        return ride

    def update(self, instance, validated_data):
        """Update an existing ride."""
        rider_id = validated_data.pop('id_rider_id', None)
        driver_id = validated_data.pop('id_driver_id', None)
        
        if rider_id:
            instance.id_rider_id = rider_id.id_user
        if driver_id:
            instance.id_driver_id = driver_id.id_user
            
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        
        instance.save()
        return instance


class APITokenSerializer(serializers.ModelSerializer):
    """
    Serializer for the APIToken model.
    """

    user_email = serializers.EmailField(write_only=True, required=False)
    user = UserSerializer(read_only=True)

    class Meta:
        model = APIToken
        fields = ['key', 'user', 'user_email', 'created_at']
        read_only_fields = ['key', 'created_at']

    def create(self, validated_data):
        """
        Create or retrieve an API token for a user.
        
        Only admin users can create tokens. If a token already exists
        for the user, return that token instead.
        """
        request = self.context.get('request')
        user_email = validated_data.get('user_email')

        # If user_email provided, create token for that user (admin only)
        if user_email:
            if not request.user.is_admin:
                raise serializers.ValidationError(
                    'Only admin users can create tokens for other users.'
                )
            try:
                target_user = User.objects.get(email=user_email)
            except User.DoesNotExist:
                raise serializers.ValidationError(
                    f'User with email {user_email} not found.'
                )
        else:
            # Create token for requesting user
            target_user = request.user

        # Check if token already exists
        try:
            existing_token = APIToken.objects.get(user=target_user)
            return existing_token
        except APIToken.DoesNotExist:
            # Create new token
            token = APIToken.objects.create(user=target_user)
            return token

