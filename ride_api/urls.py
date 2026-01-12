"""
URL configuration for ride_api project.

API Endpoints:
    /api/users/         - User CRUD operations
    /api/rides/         - Ride CRUD with filtering, sorting, pagination
    /api/ride-events/   - RideEvent CRUD operations
    /api/tokens/        - API token creation/retrieval
    /api/schema/        - OpenAPI schema
    /api/docs/          - Swagger UI documentation
    /admin/             - Django admin interface
"""

from django.contrib import admin
from django.urls import path, include
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularSwaggerView,
    SpectacularRedocView,
)

urlpatterns = [
    # Django admin
    path('admin/', admin.site.urls),
    
    # API endpoints
    path('api/', include('rides.urls')),
    
    # API documentation
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),
]
