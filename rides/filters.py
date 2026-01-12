"""
Filters for the Ride Management API.

This module implements custom filters for the Ride model
supporting filtering by status and rider email.
"""

from django_filters import rest_framework as filters
from .models import Ride


class RideFilter(filters.FilterSet):
    """
    Filter class for Ride model.
    
    Supports filtering by:
    - status: Exact match on ride status
    - rider_email: Exact match on rider's email address
    """

    status = filters.CharFilter(field_name='status', lookup_expr='exact')
    rider_email = filters.CharFilter(
        field_name='id_rider__email',
        lookup_expr='exact'
    )

    class Meta:
        model = Ride
        fields = ['status', 'rider_email']

