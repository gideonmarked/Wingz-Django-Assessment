# API Usage Guide

This guide explains how to **authenticate** and **call the API** (with real curl examples).

## Base URLs

- **API base**: `http://127.0.0.1:8000/api/`
- **Swagger UI**: `http://127.0.0.1:8000/api/docs/`
- **ReDoc**: `http://127.0.0.1:8000/api/redoc/`
- **OpenAPI schema**: `http://127.0.0.1:8000/api/schema/`

If you started the server on a different port (e.g. `8001`), replace `8000` accordingly.

## How to test the core assessment requirements

This checklist maps directly to the requirements in `requirements.md`.

### Setup for testing

1) Install and run the app (see `INSTALLATION.md` / `README.md`).

2) Create a starter admin (recommended):

```bash
python manage.py create_starter_admin
```

Default admin:
- **Email**: `admin@example.com`
- **Password**: `adminpass123`

### 1) DRF + CRUD via ViewSets

With a valid token (see next section), verify CRUD endpoints:

- **Users**: `GET/POST /api/users/`, `GET/PATCH/DELETE /api/users/{id}/`
- **Rides**: `GET/POST /api/rides/`, `GET/PATCH/DELETE /api/rides/{id}/`
- **Ride events**: `GET/POST /api/ride-events/`, `GET/PATCH/DELETE /api/ride-events/{id}/`

### 2) Authentication (admin-only) + token creation

Generate/retrieve a token by logging in with admin credentials:

- `POST /api/tokens/`
- Body: `{"email":"admin@example.com","password":"adminpass123"}`

Expected behavior:
- If token **does not exist**: creates + returns token (**201**)
- If token **already exists**: returns existing token (**200**)

Then include the token on requests:
- `Authorization: Token <YOUR_TOKEN>`

### 3) Ride List API requirements

Use `GET /api/rides/` and verify:

- **Pagination**: `?page=2`
- **Filter by status**: `?status=en-route`
- **Filter by rider email**: `?rider_email=rider1@example.com`
- **Sort by pickup_time**: `?ordering=pickup_time` (or `-pickup_time`)
- **Sort by distance to pickup**:
  - `?ordering=distance_to_pickup&latitude=40.7128&longitude=-74.0060`
  - (or `-distance_to_pickup`)

### 4) Performance requirement: `todays_ride_events`

Verify rides include a `todays_ride_events` field and that it only contains events from the last 24 hours:

- `GET /api/rides/` (list)
- `GET /api/rides/{id}/` (detail)

### 5) Extras: caching (2 minutes)

Repeat the same request within ~2 minutes (same URL + query params), e.g.:

- `GET /api/rides/?page=1`

The second response should be served from cache (faster, and the server should not re-run the full DB work).

## Authentication (required)

All endpoints require token auth:

- Header format: `Authorization: Token <YOUR_TOKEN>`

Example:

```bash
curl -sS http://127.0.0.1:8000/api/users/ \\
  -H "Authorization: Token YOUR_TOKEN_HERE"
```

## Getting a token

Token endpoint:

- `POST /api/tokens/`

### Token rules (as implemented)

- Tokens are **only created for the admin’s own account**
- If the admin already has a token, the API **returns the existing token**

### Option A: Seed sample data (fastest)

```bash
python manage.py seed_data
```

This creates an admin user and an API token (see console output), plus sample rides/events.

### Option A2: Create a starter admin only (no sample rides)

```bash
python manage.py create_starter_admin
```

Default credentials:
- **Email**: `admin@example.com`
- **Password**: `adminpass123`

### Option B: Create/retrieve a token via the API (admin login)

Send the admin credentials:

```bash
curl -sS -X POST http://127.0.0.1:8000/api/tokens/ \\
  -H "Content-Type: application/json" \\
  -d '{\"email\":\"admin@example.com\",\"password\":\"adminpass123\"}'
```

## Key endpoints

All are under the `/api/` prefix:

- **Users**: `/api/users/`
- **Rides**: `/api/rides/`
- **Ride events**: `/api/ride-events/`
- **Tokens**: `/api/tokens/`

Each supports standard CRUD operations via Django REST Framework viewsets:

- List: `GET /api/<resource>/`
- Create: `POST /api/<resource>/`
- Retrieve: `GET /api/<resource>/{id}/`
- Update: `PUT/PATCH /api/<resource>/{id}/`
- Delete: `DELETE /api/<resource>/{id}/`

## Endpoint cookbook (practical examples)

You can use these examples with `curl`, Postman, or Insomnia.

### Recommended variables (shell)

```bash
BASE_URL="http://127.0.0.1:8000"
```

After you create a token, set:

```bash
TOKEN="YOUR_TOKEN_HERE"
```

### Users endpoints

#### List users

```bash
curl -sS "$BASE_URL/api/users/" \
  -H "Authorization: Token $TOKEN"
```

#### Create a user (driver/rider/admin)

```bash
curl -sS -X POST "$BASE_URL/api/users/" \
  -H "Authorization: Token $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"role":"driver","first_name":"Driver","last_name":"One","email":"driver1@example.com","phone_number":"+15550000001","password":"driverpass123"}'
```

#### Update a user (PATCH)

```bash
curl -sS -X PATCH "$BASE_URL/api/users/1/" \
  -H "Authorization: Token $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"phone_number":"+15550000999"}'
```

#### Delete a user

```bash
curl -sS -X DELETE "$BASE_URL/api/users/1/" \
  -H "Authorization: Token $TOKEN"
```

### Rides endpoints

#### Create a ride

Notes:
- `id_rider` and `id_driver` are **user IDs** (`id_user`)
- `pickup_time` should be an ISO-8601 datetime string

```bash
curl -sS -X POST "$BASE_URL/api/rides/" \
  -H "Authorization: Token $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"status":"en-route","id_rider":5,"id_driver":2,"pickup_latitude":40.7128,"pickup_longitude":-74.0060,"dropoff_latitude":40.7580,"dropoff_longitude":-73.9855,"pickup_time":"2026-01-12T12:00:00Z"}'
```

#### List rides

```bash
curl -sS "$BASE_URL/api/rides/" \
  -H "Authorization: Token $TOKEN"
```

#### Retrieve a ride (detail)

```bash
curl -sS "$BASE_URL/api/rides/1/" \
  -H "Authorization: Token $TOKEN"
```

#### Update ride status (PATCH)

```bash
curl -sS -X PATCH "$BASE_URL/api/rides/1/" \
  -H "Authorization: Token $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"status":"pickup"}'
```

#### Delete a ride

```bash
curl -sS -X DELETE "$BASE_URL/api/rides/1/" \
  -H "Authorization: Token $TOKEN"
```

### Ride events endpoints

#### Create a ride event

```bash
curl -sS -X POST "$BASE_URL/api/ride-events/" \
  -H "Authorization: Token $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"id_ride":1,"description":"Status changed to pickup"}'
```

#### List ride events

```bash
curl -sS "$BASE_URL/api/ride-events/" \
  -H "Authorization: Token $TOKEN"
```

#### Retrieve a ride event

```bash
curl -sS "$BASE_URL/api/ride-events/1/" \
  -H "Authorization: Token $TOKEN"
```

#### Delete a ride event

```bash
curl -sS -X DELETE "$BASE_URL/api/ride-events/1/" \
  -H "Authorization: Token $TOKEN"
```

## Pagination

List endpoints are paginated (default page size: 10).

Example:

```bash
curl -sS "http://127.0.0.1:8000/api/rides/?page=2" \\
  -H "Authorization: Token YOUR_TOKEN_HERE"
```

## Filtering + sorting rides

### Filter by status and rider email

```bash
curl -sS "http://127.0.0.1:8000/api/rides/?status=en-route&rider_email=rider1@example.com" \\
  -H "Authorization: Token YOUR_TOKEN_HERE"
```

### Sort by pickup time

```bash
curl -sS "http://127.0.0.1:8000/api/rides/?ordering=pickup_time" \\
  -H "Authorization: Token YOUR_TOKEN_HERE"
```

Descending (DRF style):

```bash
curl -sS "http://127.0.0.1:8000/api/rides/?ordering=-pickup_time" \\
  -H "Authorization: Token YOUR_TOKEN_HERE"
```

Ascending/descending (explicit):

```bash
curl -sS "http://127.0.0.1:8000/api/rides/?ordering=pickup_time&direction=asc" \\
  -H "Authorization: Token YOUR_TOKEN_HERE"
```

```bash
curl -sS "http://127.0.0.1:8000/api/rides/?ordering=pickup_time&direction=desc" \\
  -H "Authorization: Token YOUR_TOKEN_HERE"
```

### Sort by distance to pickup (requires latitude + longitude)

```bash
curl -sS "http://127.0.0.1:8000/api/rides/?ordering=distance_to_pickup&latitude=40.7128&longitude=-74.0060" \\
  -H "Authorization: Token YOUR_TOKEN_HERE"
```

Descending (DRF style):

```bash
curl -sS "http://127.0.0.1:8000/api/rides/?ordering=-distance_to_pickup&latitude=40.7128&longitude=-74.0060" \\
  -H "Authorization: Token YOUR_TOKEN_HERE"
```

Ascending/descending (explicit):

```bash
curl -sS "http://127.0.0.1:8000/api/rides/?ordering=distance_to_pickup&direction=asc&latitude=40.7128&longitude=-74.0060" \\
  -H "Authorization: Token YOUR_TOKEN_HERE"
```

```bash
curl -sS "http://127.0.0.1:8000/api/rides/?ordering=distance_to_pickup&direction=desc&latitude=40.7128&longitude=-74.0060" \\
  -H "Authorization: Token YOUR_TOKEN_HERE"
```

## Common gotchas

- **`/` returns 404**: the project does not register a root route. Use `/api/` or `/api/docs/`.
- **403 errors**: all API endpoints require an authenticated **admin** user (by design for this assessment).

## Testing with Insomnia or Postman

### Installing Insomnia

- **Windows/macOS/Linux**: download from the official page: `https://insomnia.rest/download`
- **Ubuntu/WSL2 (CLI install)** (from Insomnia/Kong package repo):

```bash
curl -1sLf 'https://packages.konghq.com/public/insomnia/setup.deb.sh' | sudo -E bash
sudo apt-get update
sudo apt-get install -y insomnia
```

### Installing Postman

- **Windows/macOS/Linux**: download from the official page: `https://www.postman.com/downloads/`
- **Ubuntu (Snap)**:

```bash
sudo snap install postman
```

### WSL2 note (recommended workflow)

If you’re developing in **WSL2**, the simplest workflow is:

- Install **Postman/Insomnia on Windows**
- Run Django in WSL2 (`python manage.py runserver 8000`)
- Use `http://localhost:8000` in Postman/Insomnia (WSL2 forwards localhost)

### Postman setup (step-by-step)

1) **Create an Environment** (optional but recommended)
   - `base_url` = `http://localhost:8000`
   - `token` = (leave blank for now)

2) **Request: Create/Retrieve Token**
   - Method: `POST`
   - URL: `{{base_url}}/api/tokens/`
   - Headers:
     - `Content-Type: application/json`
   - Body (raw → JSON):

```json
{"email":"admin@example.com","password":"adminpass123"}
```

3) **Copy the returned `key`** and set it as environment variable `token`.

4) **Request: List rides (authenticated)**
   - Method: `GET`
   - URL: `{{base_url}}/api/rides/`
   - Headers:
     - `Authorization: Token {{token}}`

### Insomnia setup (step-by-step)

1) **Create an Environment** (Manage Environments)

```json
{
  "base_url": "http://localhost:8000",
  "token": ""
}
```

2) **Request: Create/Retrieve Token**
   - Method: `POST`
   - URL: `{{ base_url }}/api/tokens/`
   - Header: `Content-Type: application/json`
   - Body (JSON):

```json
{"email":"admin@example.com","password":"adminpass123"}
```

3) Copy the `key` into the `token` environment value.

4) **Request: List rides (authenticated)**
   - Method: `GET`
   - URL: `{{ base_url }}/api/rides/`
   - Header: `Authorization: Token {{ token }}`
