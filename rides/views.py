"""
ViewSets for the Ride Management API.

This module implements ViewSets with:
- CRUD operations using Django REST Framework ViewSets
- Optimized database queries (minimized to 2-3 queries)
- Pagination support
- Filtering by status and rider email
- Sorting by pickup_time and distance to pickup
- Caching for 2-minute intervals
"""

import math
from datetime import timedelta
from functools import wraps
import hashlib

from django.utils import timezone
from django.db.models import Prefetch, F, FloatField, ExpressionWrapper
from django.db.models.functions import Power, Sqrt, Radians, Cos, Sin, ATan2
from django.core.cache import cache
from django.conf import settings

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny

from django.contrib.auth import authenticate

from .models import User, Ride, RideEvent, APIToken
from .serializers import (
    UserSerializer,
    UserCreateSerializer,
    RideSerializer,
    RideCreateSerializer,
    RideEventSerializer,
    APITokenSerializer,
)
from .filters import RideFilter
from .permissions import IsAdminUser


# Cache timeout (2 minutes as per requirements)
CACHE_TIMEOUT = getattr(settings, 'CACHE_TIMEOUT', 120)


def get_cache_key(prefix, request):
    """Generate a unique cache key based on request parameters."""
    params = request.query_params.copy()
    params_str = str(sorted(params.items()))
    hash_key = hashlib.md5(params_str.encode()).hexdigest()
    return f"{prefix}:{hash_key}"


def cached_response(prefix):
    """Decorator to cache API responses for 2 minutes."""
    def decorator(func):
        @wraps(func)
        def wrapper(self, request, *args, **kwargs):
            cache_key = get_cache_key(prefix, request)
            cached_data = cache.get(cache_key)
            
            if cached_data is not None:
                return Response(cached_data)
            
            response = func(self, request, *args, **kwargs)
            
            if response.status_code == 200:
                cache.set(cache_key, response.data, CACHE_TIMEOUT)
            
            return response
        return wrapper
    return decorator


class UserViewSet(viewsets.ModelViewSet):
    """
    ViewSet for User CRUD operations.
    
    Only accessible by admin users.
    """
    
    queryset = User.objects.all()
    permission_classes = [IsAdminUser]
    
    def get_serializer_class(self):
        """Return appropriate serializer based on action."""
        if self.action == 'create':
            return UserCreateSerializer
        return UserSerializer
    
    @cached_response('users_list')
    def list(self, request, *args, **kwargs):
        """List all users with caching."""
        return super().list(request, *args, **kwargs)
    
    @cached_response('user_detail')
    def retrieve(self, request, *args, **kwargs):
        """Retrieve a user with caching."""
        return super().retrieve(request, *args, **kwargs)
    
    def create(self, request, *args, **kwargs):
        """Create a new user and invalidate cache."""
        response = super().create(request, *args, **kwargs)
        cache.delete_pattern('users_*')
        return response
    
    def update(self, request, *args, **kwargs):
        """Update a user and invalidate cache."""
        response = super().update(request, *args, **kwargs)
        cache.delete_pattern('users_*')
        return response
    
    def destroy(self, request, *args, **kwargs):
        """Delete a user and invalidate cache."""
        response = super().destroy(request, *args, **kwargs)
        cache.delete_pattern('users_*')
        return response


class RideViewSet(viewsets.ModelViewSet):
    """
    ViewSet for Ride CRUD operations with optimized queries.
    
    Features:
    - Includes related rider, driver, and today's ride events
    - Supports filtering by status and rider_email
    - Supports sorting by pickup_time and distance_to_pickup
    - Optimized to use only 2-3 database queries
    - 2-minute caching for list and retrieve operations
    
    Query Parameters:
    - status: Filter by ride status (e.g., 'en-route', 'pickup', 'dropoff')
    - rider_email: Filter by rider's email address
    - ordering: Sort by 'pickup_time' or 'distance_to_pickup'
    - latitude: User's current latitude (required for distance sorting)
    - longitude: User's current longitude (required for distance sorting)
    """
    
    permission_classes = [IsAdminUser]
    filterset_class = RideFilter
    ordering_fields = ['pickup_time', 'distance_to_pickup']
    ordering = ['-pickup_time']
    
    # Flag to track if distance ordering is being used
    _using_distance_ordering = False
    
    def get_serializer_class(self):
        """Return appropriate serializer based on action."""
        if self.action in ['create', 'update', 'partial_update']:
            return RideCreateSerializer
        return RideSerializer
    
    def get_queryset(self):
        """
        Return optimized queryset with related objects.
        
        Uses:
        - select_related for rider and driver (single JOIN query)
        - Prefetch for todays_ride_events (filtered to last 24 hours)
        
        This achieves the 2-3 query requirement:
        1. Main query with JOINs for rider/driver
        2. Prefetch query for today's ride events
        3. Count query for pagination (if paginated)
        """
        # Get current time and 24 hours ago
        now = timezone.now()
        twenty_four_hours_ago = now - timedelta(hours=24)
        
        # Prefetch only today's ride events for performance
        todays_events_prefetch = Prefetch(
            'ride_events',
            queryset=RideEvent.objects.filter(
                created_at__gte=twenty_four_hours_ago
            ).order_by('-created_at'),
            to_attr='todays_ride_events'
        )
        
        queryset = Ride.objects.select_related(
            'id_rider',
            'id_driver'
        ).prefetch_related(
            todays_events_prefetch
        )
        
        # Handle distance-based sorting
        latitude = self.request.query_params.get('latitude')
        longitude = self.request.query_params.get('longitude')
        ordering = self.request.query_params.get('ordering', '')
        direction = (self.request.query_params.get('direction') or '').lower()
        ordering_field = ordering.lstrip('-')
        
        # If the client uses direction=asc|desc, `ordering` might not include a "-" prefix,
        # so we check the normalized field name.
        if ordering_field == 'distance_to_pickup' and latitude and longitude:
            try:
                user_lat = float(latitude)
                user_lon = float(longitude)
                
                # Use Haversine formula for distance calculation
                # This is more efficient than Python-based calculation
                # and allows database-level sorting with pagination
                queryset = self._annotate_with_distance(queryset, user_lat, user_lon)
                
                # Set flag to indicate distance ordering is being used
                self._using_distance_ordering = True
                if direction in ('asc', 'desc'):
                    self._distance_ordering_desc = (direction == 'desc')
                else:
                    self._distance_ordering_desc = ordering.startswith('-')
                    
            except (ValueError, TypeError):
                pass
        
        return queryset
    
    def filter_queryset(self, queryset):
        """
        Override filter_queryset to handle distance ordering properly.
        
        DRF's OrderingFilter would override our distance ordering,
        so we apply it after the filter backends run.
        """
        # Apply all filter backends except ordering if we handle ordering ourselves:
        # - distance ordering (we apply after filters)
        # - direction param (asc/desc) overrides DRF's OrderingFilter
        direction = (self.request.query_params.get('direction') or '').lower()
        ordering = self.request.query_params.get('ordering', '')
        ordering_field = ordering.lstrip('-')
        use_direction_ordering = direction in ('asc', 'desc') and ordering_field in self.ordering_fields

        # Apply all filter backends except ordering if using distance or direction ordering
        for backend in list(self.filter_backends):
            if (self._using_distance_ordering or use_direction_ordering) and hasattr(backend, 'get_ordering'):
                # Skip the ordering filter, we'll handle it ourselves
                continue
            queryset = backend().filter_queryset(self.request, queryset, self)
        
        # Apply ordering if requested
        if self._using_distance_ordering:
            if self._distance_ordering_desc:
                queryset = queryset.order_by('-distance_to_pickup')
            else:
                queryset = queryset.order_by('distance_to_pickup')
            # Reset flag
            self._using_distance_ordering = False

        elif use_direction_ordering:
            prefix = '-' if direction == 'desc' else ''
            queryset = queryset.order_by(f'{prefix}{ordering_field}')
        
        return queryset
    
    def _annotate_with_distance(self, queryset, user_lat, user_lon):
        """
        Annotate queryset with distance to pickup using Haversine formula.
        
        For SQLite, we use a simplified Euclidean approximation since SQLite
        doesn't have built-in trigonometric functions. For production with
        PostgreSQL, you would use PostGIS or proper Haversine implementation.
        
        The Euclidean approximation works well for small distances and is
        sufficient for sorting purposes.
        """
        # Earth's radius in kilometers
        R = 6371.0
        
        # Convert degrees to approximate distance (simplified for SQLite)
        # This uses a Euclidean approximation that works for sorting
        # For production, use PostGIS with proper geodetic calculations
        
        # Latitude difference (approximately 111km per degree)
        lat_diff = (F('pickup_latitude') - user_lat) * 111.0
        
        # Longitude difference (varies by latitude, using cos approximation)
        # Using the user's latitude for the cosine approximation
        lon_scale = math.cos(math.radians(user_lat)) * 111.0
        lon_diff = (F('pickup_longitude') - user_lon) * lon_scale
        
        # Euclidean distance approximation
        distance = Sqrt(
            Power(lat_diff, 2) + Power(lon_diff, 2)
        )
        
        return queryset.annotate(
            distance_to_pickup=ExpressionWrapper(
                distance,
                output_field=FloatField()
            )
        )
    
    def list(self, request, *args, **kwargs):
        """
        List rides with caching.
        
        Cache is based on all query parameters including filters,
        pagination, and sorting options.
        """
        cache_key = get_cache_key('rides_list', request)
        cached_data = cache.get(cache_key)
        
        if cached_data is not None:
            return Response(cached_data)
        
        response = super().list(request, *args, **kwargs)
        
        if response.status_code == 200:
            cache.set(cache_key, response.data, CACHE_TIMEOUT)
        
        return response
    
    def retrieve(self, request, *args, **kwargs):
        """Retrieve a single ride with caching."""
        pk = kwargs.get('pk')
        cache_key = f'ride_detail:{pk}'
        cached_data = cache.get(cache_key)
        
        if cached_data is not None:
            return Response(cached_data)
        
        response = super().retrieve(request, *args, **kwargs)
        
        if response.status_code == 200:
            cache.set(cache_key, response.data, CACHE_TIMEOUT)
        
        return response
    
    def create(self, request, *args, **kwargs):
        """Create a new ride and invalidate relevant caches."""
        response = super().create(request, *args, **kwargs)
        self._invalidate_ride_cache()
        return response
    
    def update(self, request, *args, **kwargs):
        """Update a ride and invalidate relevant caches."""
        response = super().update(request, *args, **kwargs)
        pk = kwargs.get('pk')
        cache.delete(f'ride_detail:{pk}')
        self._invalidate_ride_cache()
        return response
    
    def destroy(self, request, *args, **kwargs):
        """Delete a ride and invalidate relevant caches."""
        pk = kwargs.get('pk')
        response = super().destroy(request, *args, **kwargs)
        cache.delete(f'ride_detail:{pk}')
        self._invalidate_ride_cache()
        return response
    
    def _invalidate_ride_cache(self):
        """Invalidate all ride-related list caches."""
        # For locmem cache, we can't use patterns, so we clear all
        # In production with Redis, you'd use cache.delete_pattern('rides_*')
        cache.clear()


class RideEventViewSet(viewsets.ModelViewSet):
    """
    ViewSet for RideEvent CRUD operations.
    
    Only accessible by admin users.
    """
    
    queryset = RideEvent.objects.select_related('id_ride').order_by('-created_at')
    serializer_class = RideEventSerializer
    permission_classes = [IsAdminUser]
    ordering_fields = ['created_at']
    ordering = ['-created_at']
    
    def list(self, request, *args, **kwargs):
        """List ride events with caching."""
        cache_key = get_cache_key('ride_events_list', request)
        cached_data = cache.get(cache_key)
        
        if cached_data is not None:
            return Response(cached_data)
        
        response = super().list(request, *args, **kwargs)
        
        if response.status_code == 200:
            cache.set(cache_key, response.data, CACHE_TIMEOUT)
        
        return response
    
    def create(self, request, *args, **kwargs):
        """Create a ride event and invalidate caches."""
        response = super().create(request, *args, **kwargs)
        cache.clear()
        return response


class CreateTokenView(APIView):
    """
    API endpoint for creating/retrieving API tokens.
    
    POST /api/tokens/
    - Admin users request a token for their **own account** by providing login credentials
    - If a token already exists for the user, returns the existing token
    
    Request body:
        {
            "email": "admin@example.com",
            "password": "adminpass123"
        }
    
    Response:
        {
            "key": "token_key_here",
            "user": { ... user details ... },
            "created_at": "2024-01-01T00:00:00Z"
        }
    """
    
    permission_classes = [AllowAny]
    
    def post(self, request):
        """Create or retrieve an API token for the authenticated admin user."""
        # Accept either "email" (preferred) or legacy "user_email"
        email = request.data.get("email") or request.data.get("user_email")
        password = request.data.get("password")

        if not email or not password:
            return Response(
                {"error": "email and password are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Authenticate using Django auth backend (USERNAME_FIELD is email)
        user = authenticate(request=request, username=email, password=password)
        if user is None:
            return Response(
                {"error": "Invalid credentials."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        if not user.is_active:
            return Response(
                {"error": "User inactive or deleted."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        if not getattr(user, "is_admin", False):
            return Response(
                {"error": "Only admin users can create tokens."},
                status=status.HTTP_403_FORBIDDEN,
            )

        token, created = APIToken.objects.get_or_create(user=user)
        
        serializer = APITokenSerializer(token)
        return Response(
            serializer.data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK
        )
    
    def get(self, request):
        """Get the current user's token if it exists (requires token auth)."""
        if not request.user or not request.user.is_authenticated:
            return Response(
                {"error": "Authentication required."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        if not getattr(request.user, "is_admin", False):
            return Response(
                {"error": "Only admin users can access tokens."},
                status=status.HTTP_403_FORBIDDEN,
            )

        try:
            token = APIToken.objects.get(user=request.user)
            serializer = APITokenSerializer(token)
            return Response(serializer.data)
        except APIToken.DoesNotExist:
            return Response(
                {'error': 'No token exists for this user. Use POST to create one.'},
                status=status.HTTP_404_NOT_FOUND
            )
