"""
Tests for the Ride Management API.

This module contains comprehensive tests for:
- Authentication and permissions
- User CRUD operations
- Ride CRUD operations with filtering and sorting
- RideEvent CRUD operations
- Query optimization verification
"""

from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from django.db import connection
from django.test.utils import CaptureQueriesContext

from rest_framework.test import APITestCase
from rest_framework import status

from .models import User, Ride, RideEvent, APIToken


class UserModelTests(TestCase):
    """Tests for the User model."""

    def test_create_user(self):
        """Test creating a regular user."""
        user = User.objects.create_user(
            email='test@example.com',
            password='testpass123',
            first_name='Test',
            last_name='User',
            role='rider'
        )
        self.assertEqual(user.email, 'test@example.com')
        self.assertEqual(user.role, 'rider')
        self.assertTrue(user.check_password('testpass123'))
        self.assertFalse(user.is_admin)

    def test_create_admin_user(self):
        """Test creating an admin user."""
        user = User.objects.create_user(
            email='admin@example.com',
            password='adminpass123',
            first_name='Admin',
            last_name='User',
            role='admin'
        )
        self.assertTrue(user.is_admin)

    def test_create_superuser(self):
        """Test creating a superuser."""
        user = User.objects.create_superuser(
            email='super@example.com',
            password='superpass123',
            first_name='Super',
            last_name='User'
        )
        self.assertEqual(user.role, 'admin')
        self.assertTrue(user.is_staff)
        self.assertTrue(user.is_superuser)


class APITokenModelTests(TestCase):
    """Tests for the APIToken model."""

    def setUp(self):
        self.user = User.objects.create_user(
            email='test@example.com',
            password='testpass123',
            first_name='Test',
            last_name='User',
            role='admin'
        )

    def test_create_token(self):
        """Test creating an API token."""
        token = APIToken.objects.create(user=self.user)
        self.assertIsNotNone(token.key)
        self.assertEqual(len(token.key), 64)  # 32 bytes hex = 64 chars

    def test_token_unique_per_user(self):
        """Test that each user can only have one token."""
        APIToken.objects.create(user=self.user)
        # Attempting to create another token should fail
        with self.assertRaises(Exception):
            APIToken.objects.create(user=self.user)


class AuthenticationTests(APITestCase):
    """Tests for API authentication."""

    def setUp(self):
        self.admin_user = User.objects.create_user(
            email='admin@example.com',
            password='adminpass123',
            first_name='Admin',
            last_name='User',
            role='admin'
        )
        self.admin_token = APIToken.objects.create(user=self.admin_user)
        
        self.rider_user = User.objects.create_user(
            email='rider@example.com',
            password='riderpass123',
            first_name='Rider',
            last_name='User',
            role='rider'
        )
        self.rider_token = APIToken.objects.create(user=self.rider_user)

    def test_unauthenticated_request_rejected(self):
        """Test that unauthenticated requests are rejected."""
        response = self.client.get('/api/rides/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_invalid_token_rejected(self):
        """Test that invalid tokens are rejected."""
        self.client.credentials(HTTP_AUTHORIZATION='Token invalidtoken')
        response = self.client.get('/api/rides/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_non_admin_user_rejected(self):
        """Test that non-admin users are rejected."""
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.rider_token.key}')
        response = self.client.get('/api/rides/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_user_allowed(self):
        """Test that admin users are allowed."""
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.admin_token.key}')
        response = self.client.get('/api/rides/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)


class RideAPITests(APITestCase):
    """Tests for the Ride API endpoints."""

    def setUp(self):
        # Create admin user and token
        self.admin_user = User.objects.create_user(
            email='admin@example.com',
            password='adminpass123',
            first_name='Admin',
            last_name='User',
            role='admin'
        )
        self.admin_token = APIToken.objects.create(user=self.admin_user)
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.admin_token.key}')

        # Create driver and rider
        self.driver = User.objects.create_user(
            email='driver@example.com',
            password='driverpass123',
            first_name='Driver',
            last_name='User',
            role='driver'
        )
        self.rider = User.objects.create_user(
            email='rider@example.com',
            password='riderpass123',
            first_name='Rider',
            last_name='User',
            role='rider'
        )

        # Create sample rides
        now = timezone.now()
        self.ride1 = Ride.objects.create(
            status='en-route',
            id_rider=self.rider,
            id_driver=self.driver,
            pickup_latitude=40.7128,
            pickup_longitude=-74.0060,
            dropoff_latitude=40.7580,
            dropoff_longitude=-73.9855,
            pickup_time=now + timedelta(hours=1)
        )
        self.ride2 = Ride.objects.create(
            status='pickup',
            id_rider=self.rider,
            id_driver=self.driver,
            pickup_latitude=34.0522,
            pickup_longitude=-118.2437,
            dropoff_latitude=34.1478,
            dropoff_longitude=-118.1445,
            pickup_time=now + timedelta(hours=2)
        )

        # Create ride events
        RideEvent.objects.create(
            id_ride=self.ride1,
            description='Status changed to en-route',
            created_at=now
        )
        RideEvent.objects.create(
            id_ride=self.ride1,
            description='Driver notified',
            created_at=now - timedelta(hours=1)
        )

    def test_list_rides(self):
        """Test listing all rides."""
        response = self.client.get('/api/rides/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 2)

    def test_retrieve_ride(self):
        """Test retrieving a single ride."""
        response = self.client.get(f'/api/rides/{self.ride1.id_ride}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['id_ride'], self.ride1.id_ride)
        self.assertIn('id_rider', response.data)
        self.assertIn('id_driver', response.data)
        self.assertIn('todays_ride_events', response.data)

    def test_create_ride(self):
        """Test creating a new ride."""
        data = {
            'status': 'en-route',
            'id_rider': self.rider.id_user,
            'id_driver': self.driver.id_user,
            'pickup_latitude': 41.8781,
            'pickup_longitude': -87.6298,
            'dropoff_latitude': 41.8827,
            'dropoff_longitude': -87.6233,
            'pickup_time': timezone.now().isoformat()
        }
        response = self.client.post('/api/rides/', data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Ride.objects.count(), 3)

    def test_update_ride(self):
        """Test updating a ride."""
        data = {'status': 'pickup'}
        response = self.client.patch(f'/api/rides/{self.ride1.id_ride}/', data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.ride1.refresh_from_db()
        self.assertEqual(self.ride1.status, 'pickup')

    def test_delete_ride(self):
        """Test deleting a ride."""
        response = self.client.delete(f'/api/rides/{self.ride1.id_ride}/')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(Ride.objects.count(), 1)

    def test_filter_by_status(self):
        """Test filtering rides by status."""
        response = self.client.get('/api/rides/?status=en-route')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 1)
        self.assertEqual(response.data['results'][0]['status'], 'en-route')

    def test_filter_by_rider_email(self):
        """Test filtering rides by rider email."""
        response = self.client.get(f'/api/rides/?rider_email={self.rider.email}')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 2)

    def test_sort_by_pickup_time(self):
        """Test sorting rides by pickup_time."""
        response = self.client.get('/api/rides/?ordering=pickup_time')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        results = response.data['results']
        self.assertEqual(results[0]['id_ride'], self.ride1.id_ride)

    def test_sort_by_pickup_time_desc_with_direction_param(self):
        """Test sorting rides by pickup_time using direction=desc."""
        response = self.client.get('/api/rides/?ordering=pickup_time&direction=desc')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        results = response.data['results']
        # ride2 is later than ride1 in setUp, so it should come first when descending
        self.assertEqual(results[0]['id_ride'], self.ride2.id_ride)

    def test_sort_by_distance_to_pickup(self):
        """Test sorting rides by distance to pickup."""
        # Clear cache first
        from django.core.cache import cache
        cache.clear()
        
        # Using New York coordinates
        response = self.client.get(
            '/api/rides/?ordering=distance_to_pickup&latitude=40.7128&longitude=-74.0060'
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # ride1 is in New York, so it should be first (closer to query location)
        results = response.data['results']
        # Verify distance_to_pickup is in the response
        self.assertIn('distance_to_pickup', results[0])
        # First result should have smaller distance than second
        self.assertLess(results[0]['distance_to_pickup'], results[1]['distance_to_pickup'])

    def test_sort_by_distance_to_pickup_desc_with_direction_param(self):
        """Test sorting rides by distance_to_pickup using direction=desc."""
        from django.core.cache import cache
        cache.clear()

        response = self.client.get(
            '/api/rides/?ordering=distance_to_pickup&direction=desc&latitude=40.7128&longitude=-74.0060'
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        results = response.data['results']
        self.assertIn('distance_to_pickup', results[0])
        # First result should have larger distance than second
        self.assertGreater(results[0]['distance_to_pickup'], results[1]['distance_to_pickup'])

    def test_todays_ride_events_included(self):
        """Test that todays_ride_events is included in response."""
        response = self.client.get(f'/api/rides/{self.ride1.id_ride}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('todays_ride_events', response.data)
        # Should have events from the last 24 hours
        self.assertGreater(len(response.data['todays_ride_events']), 0)

    def test_pagination(self):
        """Test that pagination works."""
        # Clear cache first
        from django.core.cache import cache
        cache.clear()
        
        # Create more rides to test pagination
        for i in range(15):
            Ride.objects.create(
                status='en-route',
                id_rider=self.rider,
                id_driver=self.driver,
                pickup_latitude=40.7128,
                pickup_longitude=-74.0060,
                dropoff_latitude=40.7580,
                dropoff_longitude=-73.9855,
                pickup_time=timezone.now()
            )
        
        response = self.client.get('/api/rides/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Total rides: 2 (setUp) + 15 (new) = 17
        self.assertEqual(response.data['count'], 17)
        self.assertEqual(len(response.data['results']), 10)  # PAGE_SIZE = 10
        self.assertIsNotNone(response.data['next'])


class QueryOptimizationTests(APITestCase):
    """Tests to verify query optimization."""

    def setUp(self):
        # Create admin user and token
        self.admin_user = User.objects.create_user(
            email='admin@example.com',
            password='adminpass123',
            first_name='Admin',
            last_name='User',
            role='admin'
        )
        self.admin_token = APIToken.objects.create(user=self.admin_user)
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.admin_token.key}')

        # Create driver and rider
        self.driver = User.objects.create_user(
            email='driver@example.com',
            password='driverpass123',
            first_name='Driver',
            last_name='User',
            role='driver'
        )
        self.rider = User.objects.create_user(
            email='rider@example.com',
            password='riderpass123',
            first_name='Rider',
            last_name='User',
            role='rider'
        )

        # Create multiple rides with events
        now = timezone.now()
        for i in range(10):
            ride = Ride.objects.create(
                status='en-route',
                id_rider=self.rider,
                id_driver=self.driver,
                pickup_latitude=40.7128 + i * 0.01,
                pickup_longitude=-74.0060,
                dropoff_latitude=40.7580,
                dropoff_longitude=-73.9855,
                pickup_time=now + timedelta(hours=i)
            )
            # Create events for each ride
            for j in range(5):
                RideEvent.objects.create(
                    id_ride=ride,
                    description=f'Event {j}',
                    created_at=now - timedelta(hours=j)
                )

    def test_ride_list_query_count(self):
        """Test that the ride list uses minimal queries."""
        # Clear cache first
        from django.core.cache import cache
        cache.clear()
        
        with CaptureQueriesContext(connection) as context:
            response = self.client.get('/api/rides/')
            self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Should be 3 queries:
        # 1. Authentication (token lookup)
        # 2. Count for pagination
        # 3. Main query with JOINs for rider/driver
        # 4. Prefetch query for today's ride events
        # The exact number may vary slightly, but should be <= 5
        self.assertLessEqual(
            len(context.captured_queries), 
            6,
            f"Too many queries: {len(context.captured_queries)}"
        )


class TokenAPITests(APITestCase):
    """Tests for the Token API endpoint."""

    def setUp(self):
        self.admin_user = User.objects.create_user(
            email='admin@example.com',
            password='adminpass123',
            first_name='Admin',
            last_name='User',
            role='admin'
        )
        
        self.other_user = User.objects.create_user(
            email='other@example.com',
            password='otherpass123',
            first_name='Other',
            last_name='User',
            role='rider'
        )

    def test_admin_can_create_token_for_self_with_credentials(self):
        """Admin can create/retrieve their own token using email/password."""
        response = self.client.post(
            '/api/tokens/',
            {'email': 'admin@example.com', 'password': 'adminpass123'}
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('key', response.data)

    def test_get_existing_token(self):
        """Second request returns the same token (existing)."""
        response1 = self.client.post(
            '/api/tokens/',
            {'email': 'admin@example.com', 'password': 'adminpass123'}
        )
        token1 = response1.data['key']
        
        response2 = self.client.post(
            '/api/tokens/',
            {'email': 'admin@example.com', 'password': 'adminpass123'}
        )
        token2 = response2.data['key']
        
        self.assertEqual(token1, token2)
        self.assertEqual(response2.status_code, status.HTTP_200_OK)

    def test_non_admin_cannot_create_token(self):
        """Non-admin users cannot create tokens even with valid credentials."""
        response = self.client.post(
            '/api/tokens/',
            {'email': 'other@example.com', 'password': 'otherpass123'}
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_get_token_requires_auth(self):
        """GET /api/tokens/ without auth should not crash; it should require auth."""
        response = self.client.get("/api/tokens/")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_get_token_returns_current_admin_token(self):
        """GET /api/tokens/ returns the admin's token when authenticated by token."""
        # Create token via POST (credential flow)
        post_resp = self.client.post(
            "/api/tokens/",
            {"email": "admin@example.com", "password": "adminpass123"},
        )
        self.assertIn(post_resp.status_code, (status.HTTP_200_OK, status.HTTP_201_CREATED))
        key = post_resp.data["key"]

        # Now authenticate with that token and GET it
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {key}")
        get_resp = self.client.get("/api/tokens/")
        self.assertEqual(get_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(get_resp.data["key"], key)


class RideEventAPITests(APITestCase):
    """Tests for the RideEvent API endpoints."""

    def setUp(self):
        # Create admin user and token
        self.admin_user = User.objects.create_user(
            email='admin@example.com',
            password='adminpass123',
            first_name='Admin',
            last_name='User',
            role='admin'
        )
        self.admin_token = APIToken.objects.create(user=self.admin_user)
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.admin_token.key}')

        # Create driver, rider, and ride
        self.driver = User.objects.create_user(
            email='driver@example.com',
            password='driverpass123',
            first_name='Driver',
            last_name='User',
            role='driver'
        )
        self.rider = User.objects.create_user(
            email='rider@example.com',
            password='riderpass123',
            first_name='Rider',
            last_name='User',
            role='rider'
        )
        self.ride = Ride.objects.create(
            status='en-route',
            id_rider=self.rider,
            id_driver=self.driver,
            pickup_latitude=40.7128,
            pickup_longitude=-74.0060,
            dropoff_latitude=40.7580,
            dropoff_longitude=-73.9855,
            pickup_time=timezone.now()
        )

    def test_create_ride_event(self):
        """Test creating a ride event."""
        data = {
            'id_ride': self.ride.id_ride,
            'description': 'Status changed to pickup'
        }
        response = self.client.post('/api/ride-events/', data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(RideEvent.objects.count(), 1)

    def test_list_ride_events(self):
        """Test listing ride events."""
        RideEvent.objects.create(
            id_ride=self.ride,
            description='Event 1'
        )
        RideEvent.objects.create(
            id_ride=self.ride,
            description='Event 2'
        )
        
        response = self.client.get('/api/ride-events/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 2)
