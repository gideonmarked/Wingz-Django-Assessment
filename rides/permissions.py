"""
Custom permission classes for the Ride Management API.

This module implements permission checks to ensure only admin
users can access the API endpoints.
"""

from rest_framework import permissions


class IsAdminUser(permissions.BasePermission):
    """
    Permission class that only allows admin users.
    
    A user is considered admin if:
    - They are authenticated
    - Their role is 'admin'
    """

    message = 'Only admin users can access this API.'

    def has_permission(self, request, view):
        """
        Check if the user has admin permission.
        """
        if not request.user or not request.user.is_authenticated:
            return False
        
        return request.user.role == 'admin'


class IsAdminOrCreateToken(permissions.BasePermission):
    """
    Permission class for token creation endpoint.
    
    Allows:
    - Admin users to create tokens for any user
    - Authenticated users to view their own token
    """

    message = 'Only admin users can create tokens.'

    def has_permission(self, request, view):
        """
        Check permissions based on action.
        """
        if not request.user or not request.user.is_authenticated:
            return False

        # Admin users can do anything
        if request.user.role == 'admin':
            return True

        # Non-admin users can only view their own token
        if request.method in permissions.SAFE_METHODS:
            return True

        return False

