# Wingz Ride API

A RESTful API built with Django REST Framework for managing ride information.

## Setup

```bash
# Create and activate virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run migrations
python manage.py migrate

# Seed sample data (creates admin user: admin@wingz.com / admin123)
python manage.py seed_data

# Run the server
python manage.py runserver
```

## Authentication

All API endpoints require authentication with a user whose `role` is `"admin"`.

Using HTTP Basic Auth:
```
Authorization: Basic <base64(admin@wingz.com:admin123)>
```

## API Endpoints

Base URL: `/api/`

| Endpoint | Methods | Description |
|----------|---------|-------------|
| `/api/rides/` | GET, POST | List/Create rides |
| `/api/rides/{id}/` | GET, PUT, PATCH, DELETE | Retrieve/Update/Delete ride |
| `/api/users/` | GET, POST | List/Create users |
| `/api/ride-events/` | GET, POST | List/Create ride events |

### Ride List Filtering

| Parameter | Description | Example |
|-----------|-------------|---------|
| `status` | Filter by ride status | `?status=en-route` |
| `rider_email` | Filter by rider's email | `?rider_email=rider0@wingz.com` |

### Ride List Sorting

| Parameter | Description | Example |
|-----------|-------------|---------|
| `sort_by=pickup_time` | Sort by pickup time | `?sort_by=pickup_time&order=desc` |
| `sort_by=distance` | Sort by distance to GPS point | `?sort_by=distance&latitude=33.9&longitude=-118.2` |
| `order` | Sort direction: `asc` (default) or `desc` | `?order=desc` |

### Pagination

| Parameter | Description | Default |
|-----------|-------------|---------|
| `page` | Page number | 1 |
| `page_size` | Items per page (max 100) | 10 |

## Design Decisions

### Performance (Query Optimization)

The Ride List endpoint achieves **3 total queries**:
1. `COUNT(*)` for pagination
2. Main ride query with `SELECT_RELATED` for rider and driver (single JOIN)
3. `PREFETCH_RELATED` for today's ride events (filtered to last 24 hours only)

This avoids N+1 problems and never loads the full RideEvent history.

### Distance Sorting

Uses the Equirectangular approximation computed entirely in the database:
```
distance ≈ sqrt((Δlat)² + (cos(avg_lat) × Δlng)²)
```
This is efficient for relative ordering on large tables since it avoids per-row Python computation.
The earth-radius constant is omitted because only relative order matters for sorting.

### Database Indexes

- `idx_ride_status` — speeds up status filtering
- `idx_ride_pickup_time` — speeds up pickup_time sorting
- `idx_ride_pickup_gps` — composite index on (latitude, longitude) for distance queries
- `idx_ride_event_ride_created` — composite index on (id_ride, created_at) for the filtered prefetch

### `todays_ride_events`

Uses Django's `Prefetch` with `to_attr` and a filtered queryset (`created_at >= now - 24h`).
This ensures the generated SQL only fetches recent events, not the entire event history.

---

## Bonus SQL — Trips Over 1 Hour by Month and Driver

```sql
SELECT
    strftime('%Y-%m', pickup_event.created_at) AS month,
    u.first_name || ' ' || u.last_name AS driver,
    COUNT(*) AS "Count of Trips > 1 hr"
FROM ride r
JOIN "user" u ON u.id_user = r.id_driver
JOIN ride_event pickup_event
    ON pickup_event.id_ride = r.id_ride
    AND pickup_event.description = 'Status changed to pickup'
JOIN ride_event dropoff_event
    ON dropoff_event.id_ride = r.id_ride
    AND dropoff_event.description = 'Status changed to dropoff'
WHERE (julianday(dropoff_event.created_at) - julianday(pickup_event.created_at)) * 24 > 1
GROUP BY month, driver
ORDER BY month, driver;
```

> **Note:** The above uses SQLite functions (`strftime`, `julianday`). For PostgreSQL, replace with:
> - `TO_CHAR(pickup_event.created_at, 'YYYY-MM')` for month formatting
> - `EXTRACT(EPOCH FROM (dropoff_event.created_at - pickup_event.created_at)) / 3600 > 1` for duration check

### PostgreSQL Version

```sql
SELECT
    TO_CHAR(pickup_event.created_at, 'YYYY-MM') AS month,
    u.first_name || ' ' || u.last_name AS driver,
    COUNT(*) AS "Count of Trips > 1 hr"
FROM ride r
JOIN "user" u ON u.id_user = r.id_driver
JOIN ride_event pickup_event
    ON pickup_event.id_ride = r.id_ride
    AND pickup_event.description = 'Status changed to pickup'
JOIN ride_event dropoff_event
    ON dropoff_event.id_ride = r.id_ride
    AND dropoff_event.description = 'Status changed to dropoff'
WHERE EXTRACT(EPOCH FROM (dropoff_event.created_at - pickup_event.created_at)) / 3600 > 1
GROUP BY month, driver
ORDER BY month, driver;
```
