# Ride Management API

A RESTful API built with Django REST Framework for managing ride information, including users, rides, ride events, and authentication.

## Table of Contents

- [Features](#features)
- [Tech Stack](#tech-stack)
- [Installation](#installation)
- [Configuration](#configuration)
- [Running the Application](#running-the-application)
- [API Documentation](#api-documentation)
- [API Endpoints](#api-endpoints)
- [Authentication](#authentication)
- [Performance Optimizations](#performance-optimizations)
- [Design Decisions](#design-decisions)
- [Bonus SQL Query](#bonus-sql-query)

## Features

- ✅ Full CRUD operations for Users, Rides, and RideEvents
- ✅ Token-based authentication (admin-only access)
- ✅ Pagination support for all list endpoints
- ✅ Filtering rides by status and rider email
- ✅ Sorting rides by pickup_time and distance to pickup (GPS-based)
- ✅ Optimized queries (2-3 database queries for ride list)
- ✅ `todays_ride_events` field - only retrieves events from the last 24 hours
- ✅ 2-minute caching for improved performance
- ✅ OpenAPI/Swagger documentation
- ✅ **Enhanced Admin Panel** - Full management UI for all tables

## Tech Stack

| Technology | Version |
|------------|---------|
| Python | 3.13.6 |
| Django | 5.1.4 |
| Django REST Framework | 3.15.2 |
| django-filter | 24.3 |
| drf-spectacular | 0.28.0 |
| SQLite | 3.x (development) |

## Installation

### Prerequisites

- Python 3.10 or higher
- pip (Python package manager)
- For OS-specific Python installation steps (WSL/Ubuntu/macOS/Windows), see `INSTALLATION.md`

### Step-by-Step Setup

1. **Clone the repository**

   ```bash
   git clone <repository-url>
   cd python-django-assessment
   ```

2. **Create a virtual environment**

   ```bash
   python3 -m venv venv
   ```

3. **Activate the virtual environment**

   On macOS/Linux:
   ```bash
   source venv/bin/activate
   ```

   On Windows:
   ```bash
   venv\Scripts\activate
   ```

4. **Install dependencies**

   ```bash
   pip install -r requirements.txt
   ```

5. **Run database migrations**

   ```bash
   python manage.py migrate
   ```

6. **Seed the database with sample data (optional)**

   ```bash
   python manage.py seed_data
   ```

   This creates:
   - 1 admin user (`admin@example.com` / `adminpass123`)
   - 3 driver users
   - 3 rider users
   - 50 sample rides with various statuses
   - Ride events including pickup/dropoff events
   - API token for the admin user

6a. **Create a starter admin (minimal setup, no sample rides)**

If you just want an admin login + token without seeding sample data:

```bash
python manage.py create_starter_admin
```

Default credentials:
- **Email**: `admin@example.com`
- **Password**: `adminpass123`

7. **Create a superuser (if not using seed_data)**

   ```bash
   python manage.py createsuperuser
   ```

## Configuration

### Environment Variables

Create a `.env` file in the project root (optional):

```env
SECRET_KEY=your-secret-key-here
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
```

### Default Configuration

| Setting | Default Value |
|---------|---------------|
| DEBUG | True |
| CACHE_TIMEOUT | 120 seconds (2 minutes) |
| PAGE_SIZE | 10 |
| DATABASE | SQLite |

## Running the Application

1. **Start the development server**

   ```bash
   python manage.py runserver
   ```

2. **Access the application**

   - API Root: http://localhost:8000/api/
   - **Admin Panel**: http://localhost:8000/admin/
   - Swagger Docs: http://localhost:8000/api/docs/
   - ReDoc: http://localhost:8000/api/redoc/

## Admin Panel (Management UI)

The Django Admin Panel provides a full-featured management interface for all data.

### Accessing the Admin Panel

1. Navigate to http://localhost:8000/admin/
2. Login with admin credentials:
   - **Email**: `admin@example.com`
   - **Password**: `adminpass123`

### Admin Features

#### User Management
- **View all users** with role badges (Admin/Driver/Rider)
- **Add new users** with role assignment
- **Bulk actions**: Set role to Admin/Driver/Rider, Activate/Deactivate users
- **Inline views**: See rides associated with each user
- **Quick filters**: Filter by role, active status, join date
- **Search**: Search by email, name, phone number

#### Ride Management  
- **View all rides** with status badges (En-Route/Pickup/Dropoff)
- **Assign riders and drivers** using autocomplete search
- **Map links**: Click coordinates to view on Google Maps
- **Bulk actions**: Set status to En-Route/Pickup/Dropoff
- **Inline ride events**: View and add events directly on ride page
- **Date hierarchy**: Browse rides by date

#### Ride Events
- **View all events** with timestamps
- **Add new events** to rides
- **Link to parent ride** for easy navigation

#### API Tokens
- **View all tokens** (truncated for security)
- **Create tokens** for users
- **See user role** associated with each token

### Screenshots

The admin panel includes:
- Color-coded badges for roles and statuses
- Clickable links between related objects
- Google Maps integration for GPS coordinates
- Inline editing for related models
- Bulk action dropdowns for batch operations

## API Documentation

Interactive API documentation is available at:

- **Swagger UI**: http://localhost:8000/api/docs/
- **ReDoc**: http://localhost:8000/api/redoc/
- **OpenAPI Schema**: http://localhost:8000/api/schema/

For practical examples (auth headers, curl commands, **Postman/Insomnia setup**, filtering/sorting), see `API_USAGE.md`.

## API Endpoints

### Authentication

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/tokens/` | Create or retrieve API token |
| GET | `/api/tokens/` | Get current user's token |

### Users

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/users/` | List all users |
| POST | `/api/users/` | Create a new user |
| GET | `/api/users/{id}/` | Retrieve a user |
| PUT | `/api/users/{id}/` | Update a user |
| PATCH | `/api/users/{id}/` | Partial update a user |
| DELETE | `/api/users/{id}/` | Delete a user |

### Rides

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/rides/` | List all rides |
| POST | `/api/rides/` | Create a new ride |
| GET | `/api/rides/{id}/` | Retrieve a ride |
| PUT | `/api/rides/{id}/` | Update a ride |
| PATCH | `/api/rides/{id}/` | Partial update a ride |
| DELETE | `/api/rides/{id}/` | Delete a ride |

#### Ride List Query Parameters

| Parameter | Description | Example |
|-----------|-------------|---------|
| `status` | Filter by ride status | `?status=en-route` |
| `rider_email` | Filter by rider's email | `?rider_email=rider1@example.com` |
| `ordering` | Sort by field | `?ordering=pickup_time` or `?ordering=-pickup_time` |
| `ordering` | Sort by distance | `?ordering=distance_to_pickup&latitude=40.7128&longitude=-74.0060` |
| `page` | Page number | `?page=2` |

**Example Request with Filtering and Sorting:**

```bash
curl -X GET "http://localhost:8000/api/rides/?status=en-route&ordering=distance_to_pickup&latitude=40.7128&longitude=-74.0060" \
  -H "Authorization: Token YOUR_TOKEN_HERE"
```

### Ride Events

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/ride-events/` | List all ride events |
| POST | `/api/ride-events/` | Create a new ride event |
| GET | `/api/ride-events/{id}/` | Retrieve a ride event |
| PUT | `/api/ride-events/{id}/` | Update a ride event |
| DELETE | `/api/ride-events/{id}/` | Delete a ride event |

## Authentication

All API endpoints require authentication using API tokens. Only users with the `admin` role can access the API.

### Getting a Token

1. **Using seed data**: Run `python manage.py seed_data` (creates admin + token).

2. **Using the API (admin login)**:

   ```bash
   curl -X POST "http://localhost:8000/api/tokens/" \
     -H "Content-Type: application/json" \
     -d '{"email":"admin@example.com","password":"adminpass123"}'
   ```

### Using the Token

Include the token in the `Authorization` header:

```bash
curl -X GET "http://localhost:8000/api/rides/" \
  -H "Authorization: Token YOUR_TOKEN_HERE"
```

### Token for Testing

After running `python manage.py seed_data`, an API token is created for the admin user. You can find it by:

1. Checking the console output when running seed_data
2. Looking in the Django admin panel under "API Tokens"
3. Querying the database: `python manage.py shell -c "from rides.models import APIToken; print(APIToken.objects.first().key)"`

## Performance Optimizations

### Query Optimization

The Ride List API is optimized to use only **2-3 database queries**:

1. **Main Query**: Uses `select_related` to fetch rider and driver in a single JOIN query
2. **Prefetch Query**: Uses `Prefetch` with filtering to get only today's ride events
3. **Count Query**: Required for pagination (total count)

### Today's Ride Events

The `todays_ride_events` field uses Django's `Prefetch` object with a filtered queryset to only retrieve ride events from the last 24 hours. This prevents loading the entire RideEvent table.

```python
Prefetch(
    'ride_events',
    queryset=RideEvent.objects.filter(
        created_at__gte=twenty_four_hours_ago
    ),
    to_attr='todays_ride_events'
)
```

### Distance Sorting

Distance to pickup is calculated at the database level using an annotated field, enabling efficient sorting with pagination. The implementation uses a Euclidean approximation suitable for SQLite:

- Latitude difference: ~111km per degree
- Longitude difference: scaled by cos(latitude) for accuracy

For production with PostgreSQL, consider using PostGIS for precise geodetic calculations.

### Caching

All list and retrieve endpoints are cached for 2 minutes:

- Cache keys are generated based on request parameters
- Cache is invalidated on create, update, and delete operations
- Uses Django's locmem cache (for production, use Redis)

## Design Decisions

### 1. Custom User Model

Used Django's `AbstractBaseUser` to implement a custom User model with:
- Custom primary key (`id_user`)
- Role-based access (`admin`, `rider`, `driver`)
- Email as the username field

### 2. API Token Model

Created a separate `APIToken` model instead of using DRF's built-in Token for:
- Custom token generation
- OneToOne relationship with User
- Admin-only token creation

### 3. Distance Calculation

Implemented database-level distance calculation for efficiency:
- Allows sorting at the database level
- Supports pagination with distance sorting
- Uses Euclidean approximation for SQLite compatibility

### 4. Field Naming Convention

All field names follow the lowercase convention as specified:
- `id_ride`, `id_user`, `id_rider`, `id_driver`
- `pickup_latitude`, `pickup_longitude`
- `todays_ride_events`

### 5. Caching Strategy

Implemented a hash-based cache key system:
- Unique keys based on query parameters
- Supports filtering, sorting, and pagination
- Cache invalidation on write operations

## Bonus SQL Query

### Trips Taking More Than 1 Hour by Month and Driver

This SQL query returns the count of trips that took more than 1 hour from pickup to dropoff, grouped by month and driver:

```sql
SELECT 
    strftime('%Y-%m', pickup_event.created_at) AS month,
    CONCAT(u.first_name, ' ', u.last_name) AS driver,
    COUNT(DISTINCT r.id_ride) AS "count_of_trips_gt_1hr"
FROM ride r
INNER JOIN user u ON r.id_driver = u.id_user
INNER JOIN ride_event pickup_event ON r.id_ride = pickup_event.id_ride 
    AND pickup_event.description = 'Status changed to pickup'
INNER JOIN ride_event dropoff_event ON r.id_ride = dropoff_event.id_ride 
    AND dropoff_event.description = 'Status changed to dropoff'
WHERE 
    -- Calculate duration in seconds and check if > 1 hour (3600 seconds)
    (julianday(dropoff_event.created_at) - julianday(pickup_event.created_at)) * 86400 > 3600
GROUP BY 
    strftime('%Y-%m', pickup_event.created_at),
    u.id_user,
    u.first_name,
    u.last_name
ORDER BY 
    month DESC,
    driver ASC;
```

**For PostgreSQL:**

```sql
SELECT 
    TO_CHAR(pickup_event.created_at, 'YYYY-MM') AS month,
    CONCAT(u.first_name, ' ', u.last_name) AS driver,
    COUNT(DISTINCT r.id_ride) AS "count_of_trips_gt_1hr"
FROM ride r
INNER JOIN "user" u ON r.id_driver = u.id_user
INNER JOIN ride_event pickup_event ON r.id_ride = pickup_event.id_ride 
    AND pickup_event.description = 'Status changed to pickup'
INNER JOIN ride_event dropoff_event ON r.id_ride = dropoff_event.id_ride 
    AND dropoff_event.description = 'Status changed to dropoff'
WHERE 
    -- Calculate duration and check if > 1 hour
    EXTRACT(EPOCH FROM (dropoff_event.created_at - pickup_event.created_at)) > 3600
GROUP BY 
    TO_CHAR(pickup_event.created_at, 'YYYY-MM'),
    u.id_user,
    u.first_name,
    u.last_name
ORDER BY 
    month DESC,
    driver ASC;
```

**Sample Output:**

| month | driver | count_of_trips_gt_1hr |
|-------|--------|----------------------|
| 2024-01 | Chris H | 4 |
| 2024-01 | Howard Y | 5 |
| 2024-02 | Chris H | 3 |
| 2024-02 | Jane Doe | 2 |

## Challenges and Solutions

### Challenge 1: Efficient Distance Sorting with Pagination

**Problem**: Sorting by distance requires calculating distance for all records, which doesn't work well with database-level pagination.

**Solution**: Used database-level annotation with a Euclidean approximation formula that allows the database to sort and paginate efficiently.

### Challenge 2: Large RideEvent Table

**Problem**: The RideEvent table could grow very large, making it inefficient to retrieve all events for each ride.

**Solution**: Used Django's `Prefetch` object with a filtered queryset to only retrieve events from the last 24 hours, preventing full table scans.

### Challenge 3: Minimizing Database Queries

**Problem**: Retrieving rides with related users and events typically requires N+1 queries.

**Solution**: Combined `select_related` (for ForeignKey relationships to User) and `prefetch_related` with `Prefetch` (for filtered RideEvents) to achieve the 2-3 query requirement.

## License

This project is for assessment purposes.

