"""
Custom authentication classes for the Ride Management API.

This module implements token-based authentication that requires
all API requests to include a valid token.
"""

from rest_framework import authentication
from rest_framework import exceptions
from .models import APIToken


class TokenAuthentication(authentication.BaseAuthentication):
    """
    Custom token authentication.
    
    Clients should authenticate by passing the token key in the
    "Authorization" HTTP header, prepended with the string "Token ".
    
    Example:
        Authorization: Token 9944b09199c62bcf9418ad846dd0e4bbdfc6ee4b
    """

    keyword = 'Token'

    def authenticate(self, request):
        """
        Authenticate the request and return a tuple of (user, token).
        
        Returns None if the request does not contain valid credentials.
        Raises AuthenticationFailed if the credentials are invalid.
        """
        auth_header = request.META.get('HTTP_AUTHORIZATION', '')

        if not auth_header:
            return None

        try:
            auth_parts = auth_header.split()
            
            if len(auth_parts) != 2:
                raise exceptions.AuthenticationFailed('Invalid token header format.')
            
            if auth_parts[0].lower() != self.keyword.lower():
                return None

            token_key = auth_parts[1]
            
        except (ValueError, IndexError):
            raise exceptions.AuthenticationFailed('Invalid token header format.')

        return self.authenticate_credentials(token_key)

    def authenticate_credentials(self, key):
        """
        Validate the token key and return the associated user.
        """
        try:
            token = APIToken.objects.select_related('user').get(key=key)
        except APIToken.DoesNotExist:
            raise exceptions.AuthenticationFailed('Invalid token.')

        if not token.user.is_active:
            raise exceptions.AuthenticationFailed('User inactive or deleted.')

        return (token.user, token)

    def authenticate_header(self, request):
        """
        Return a string to be used as the value of the `WWW-Authenticate`
        header in a `401 Unauthenticated` response.
        """
        return self.keyword

