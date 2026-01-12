"""
Management command to seed the database with sample data for testing.

Usage:
    python manage.py seed_data
"""

from datetime import timedelta
import random

from django.core.management.base import BaseCommand
from django.utils import timezone

from rides.models import User, Ride, RideEvent, APIToken


class Command(BaseCommand):
    help = 'Seeds the database with sample data for testing'

    def handle(self, *args, **options):
        self.stdout.write('Seeding database...')
        
        # Create users
        users = self._create_users()
        
        # Create rides
        rides = self._create_rides(users)
        
        # Create ride events
        self._create_ride_events(rides)
        
        # Create API token for admin
        self._create_admin_token(users)
        
        self.stdout.write(self.style.SUCCESS('Database seeded successfully!'))
    
    def _create_users(self):
        """Create sample users."""
        self.stdout.write('Creating users...')
        
        users_data = [
            {
                'email': 'admin@example.com',
                'first_name': 'Admin',
                'last_name': 'User',
                'role': 'admin',
                'phone_number': '+1234567890',
                'password': 'adminpass123',
                'is_staff': True,
                'is_superuser': True,
            },
            {
                'email': 'chris.h@example.com',
                'first_name': 'Chris',
                'last_name': 'H',
                'role': 'driver',
                'phone_number': '+1234567891',
                'password': 'driverpass123',
            },
            {
                'email': 'howard.y@example.com',
                'first_name': 'Howard',
                'last_name': 'Y',
                'role': 'driver',
                'phone_number': '+1234567892',
                'password': 'driverpass123',
            },
            {
                'email': 'jane.d@example.com',
                'first_name': 'Jane',
                'last_name': 'Doe',
                'role': 'driver',
                'phone_number': '+1234567893',
                'password': 'driverpass123',
            },
            {
                'email': 'rider1@example.com',
                'first_name': 'John',
                'last_name': 'Smith',
                'role': 'rider',
                'phone_number': '+1234567894',
                'password': 'riderpass123',
            },
            {
                'email': 'rider2@example.com',
                'first_name': 'Alice',
                'last_name': 'Johnson',
                'role': 'rider',
                'phone_number': '+1234567895',
                'password': 'riderpass123',
            },
            {
                'email': 'rider3@example.com',
                'first_name': 'Bob',
                'last_name': 'Williams',
                'role': 'rider',
                'phone_number': '+1234567896',
                'password': 'riderpass123',
            },
        ]
        
        users = []
        for data in users_data:
            password = data.pop('password')
            user, created = User.objects.get_or_create(
                email=data['email'],
                defaults=data
            )
            if created:
                user.set_password(password)
                user.save()
                self.stdout.write(f'  Created user: {user.email}')
            else:
                self.stdout.write(f'  User already exists: {user.email}')
            users.append(user)
        
        return users
    
    def _create_rides(self, users):
        """Create sample rides."""
        self.stdout.write('Creating rides...')
        
        drivers = [u for u in users if u.role == 'driver']
        riders = [u for u in users if u.role == 'rider']
        
        # Sample GPS coordinates (various cities)
        locations = [
            (40.7128, -74.0060),   # New York
            (34.0522, -118.2437),  # Los Angeles
            (41.8781, -87.6298),   # Chicago
            (29.7604, -95.3698),   # Houston
            (33.4484, -112.0740),  # Phoenix
        ]
        
        statuses = ['en-route', 'pickup', 'dropoff']
        
        rides = []
        now = timezone.now()

        # Guarantee that some rides are within the last 24 hours so that
        # `todays_ride_events` always has data.
        today_rides_count = 10
        total_rides = 50

        # Create a handful of "today" rides (last 24 hours)
        for i in range(today_rides_count):
            pickup_loc = random.choice(locations)
            dropoff_loc = random.choice(locations)

            # Random time in the last 24 hours
            pickup_time = now - timedelta(
                hours=random.randint(0, 23),
                minutes=random.randint(0, 59),
            )
            
            ride = Ride.objects.create(
                status=random.choice(statuses),
                id_rider=random.choice(riders),
                id_driver=random.choice(drivers),
                pickup_latitude=pickup_loc[0] + random.uniform(-0.1, 0.1),
                pickup_longitude=pickup_loc[1] + random.uniform(-0.1, 0.1),
                dropoff_latitude=dropoff_loc[0] + random.uniform(-0.1, 0.1),
                dropoff_longitude=dropoff_loc[1] + random.uniform(-0.1, 0.1),
                pickup_time=pickup_time,
            )
            rides.append(ride)

        # Create remaining rides spread over the last 6 months (but older than 24h)
        for i in range(total_rides - today_rides_count):
            pickup_loc = random.choice(locations)
            dropoff_loc = random.choice(locations)

            # Random time in the last 6 months, at least 2 days ago
            days_ago = random.randint(2, 180)
            hours_ago = random.randint(0, 23)
            pickup_time = now - timedelta(days=days_ago, hours=hours_ago)

            ride = Ride.objects.create(
                status=random.choice(statuses),
                id_rider=random.choice(riders),
                id_driver=random.choice(drivers),
                pickup_latitude=pickup_loc[0] + random.uniform(-0.1, 0.1),
                pickup_longitude=pickup_loc[1] + random.uniform(-0.1, 0.1),
                dropoff_latitude=dropoff_loc[0] + random.uniform(-0.1, 0.1),
                dropoff_longitude=dropoff_loc[1] + random.uniform(-0.1, 0.1),
                pickup_time=pickup_time,
            )
            rides.append(ride)

        self.stdout.write(f'  Created {len(rides)} rides ({today_rides_count} within the last 24 hours)')
        return rides
    
    def _create_ride_events(self, rides):
        """Create sample ride events including pickup and dropoff events."""
        self.stdout.write('Creating ride events...')
        
        events_created = 0
        now = timezone.now()
        
        for ride in rides:
            # Create pickup event
            pickup_time = ride.pickup_time
            RideEvent.objects.create(
                id_ride=ride,
                description='Status changed to pickup',
                created_at=pickup_time,
            )
            events_created += 1

            # For "today" rides, also create one older event (>24h) to demonstrate that
            # it will NOT appear in `todays_ride_events` (which is filtered to last 24 hours).
            if (now - ride.pickup_time) < timedelta(hours=24):
                RideEvent.objects.create(
                    id_ride=ride,
                    description='Legacy event (older than 24h)',
                    created_at=now - timedelta(days=2),
                )
                events_created += 1
            
            # For completed rides, create dropoff event
            if ride.status == 'dropoff':
                # Random trip duration between 15 minutes and 2 hours
                trip_duration = timedelta(minutes=random.randint(15, 120))
                dropoff_time = pickup_time + trip_duration
                
                RideEvent.objects.create(
                    id_ride=ride,
                    description='Status changed to dropoff',
                    created_at=dropoff_time,
                )
                events_created += 1
            
            # Add some random events for today's rides
            if (now - ride.pickup_time).days < 1:
                event_descriptions = [
                    'Driver en route to pickup',
                    'Rider notified',
                    'Driver arrived at pickup',
                    'Trip started',
                    'Route updated',
                ]
                
                for j in range(random.randint(1, 3)):
                    event_time = now - timedelta(
                        hours=random.randint(0, 23),
                        minutes=random.randint(0, 59)
                    )
                    RideEvent.objects.create(
                        id_ride=ride,
                        description=random.choice(event_descriptions),
                        created_at=event_time,
                    )
                    events_created += 1
        
        self.stdout.write(f'  Created {events_created} ride events')
    
    def _create_admin_token(self, users):
        """Create API token for admin user."""
        self.stdout.write('Creating admin API token...')
        
        admin_user = next((u for u in users if u.role == 'admin'), None)
        if admin_user:
            token, created = APIToken.objects.get_or_create(user=admin_user)
            if created:
                self.stdout.write(f'  Created token for admin: {token.key}')
            else:
                self.stdout.write(f'  Token already exists for admin: {token.key}')

