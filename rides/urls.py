"""
URL configuration for the Rides API.

This module defines all API endpoints for:
- Users CRUD operations
- Rides CRUD operations with filtering and sorting
- RideEvents CRUD operations
- Token creation/retrieval
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import (
    UserViewSet,
    RideViewSet,
    RideEventViewSet,
    CreateTokenView,
)

# Create router and register viewsets
router = DefaultRouter()
router.register(r'users', UserViewSet, basename='user')
router.register(r'rides', RideViewSet, basename='ride')
router.register(r'ride-events', RideEventViewSet, basename='rideevent')

urlpatterns = [
    # ViewSet routes
    path('', include(router.urls)),
    
    # Token creation endpoint
    path('tokens/', CreateTokenView.as_view(), name='create-token'),
]

