# RentalHousing — Django/DRF Backend

A full‑featured backend for a rental housing service: listings, bookings, reviews, moderation, rich filtering and statistics. The project runs in Docker, uses MySQL, authenticates with JWT (access/refresh, httpOnly cookies supported), and ships interactive API docs (Swagger/Redoc).

---

## ✨ Features

- **Authentication & Roles**
  - Sign in with an email address and password.
  - JWT (access/refresh), optional httpOnly cookies.
  - Roles: `lessor` (host), `renter` (guest), `moderator`.
- **Listings**
  - CRUD with attributes: price, rooms, housing type, max guests, baby cribs, kitchen, parking, pets, city/district.
  - Filters & ordering:
    - `price_min` / `price_max` (>=, <=)
    - `rooms_min` / `rooms_max` (>=, <=)
    - `guests` → `max_guests__gte`
    - `baby_cribs` → `max_baby_crib__gte`
    - `has_kitchen`, `parking_available`, `pets_possible` (Choice/boolean)
    - `city`, `district`, `type_housing` (`iexact`)
    - Ordering by `created_at`, `price`, `rooms`, `max_guests`.
  - Pagination: **CursorPagination** (default, 6 items/page).
- **Bookings**
  - Created by renter, approved by lessor.
  - Statuses: `pending`, `approved`, `cancelled`, `completed`.
- **Reviews**
  - Can be created for completed bookings.
  - Moderation (`is_valid`) for moderators/admins.
  - Owner comment (`owner_comment`) for the listing owner.
- **Statistics**
  - `ListingView` — per‑listing views (user/session).
  - `ListingStats` — aggregates: `views_count`, `reviews_count`, `avg_rating`.
  - `SearchQuery` — actual search requests (keywords + params JSON).
  - `SearchQueryStats` — aggregated keyword counters.

---

## 🧱 Tech Stack

- **Python 3.12+/3.13**, **Django 5**, **Django REST Framework**
- **MySQL 8.4** (`mysqlclient`)
- **JWT** via `djangorestframework-simplejwt`
- **django-filter**, **drf-spectacular** (Swagger/Redoc)
- **Docker / Docker Compose**, **Gunicorn**, **Caddy**
- Tests: **pytest / pytest-django**

---

## 🚀 Run with Docker Compose and MySQL

Run these commands from the repository root. Skip the first line if you already have a `.env` file.

```bash
python3 scripts/init_env.py
docker compose up -d --build --wait
docker compose exec web python manage.py check --deploy --fail-level WARNING
```

The [setup script](scripts/init_env.py) generates a random Django secret key and two passwords. If `.env` already exists, the script leaves it untouched. Check that it contains your own `SECRET_KEY`, `MYSQL_PASSWORD` and `MYSQL_ROOT_PASSWORD`. You can also set `MYSQL_USER` and `MYSQL_DATABASE`. Keep credentials out of Git.

[Compose](docker-compose.yaml) sets `DJANGO_ENV=prod` and `MYSQL_HOST=db`. Once MySQL is ready, the app applies migrations, creates missing groups and collects static files. Gunicorn and MySQL are internal to the Docker network. To use phpMyAdmin at `http://localhost:8081`, run `docker compose --profile tools up -d phpmyadmin`.

**Local HTTPS.** Caddy redirects `http://localhost:8000` to `https://localhost:8443`. If the ports are in use, set `HTTP_PORT` and `HTTPS_PORT` in `.env` and adjust the URLs accordingly. For the first request, pass a copy of the local CA certificate to curl. This leaves your system trust store unchanged.

```bash
docker compose cp proxy:/data/caddy/pki/authorities/local/root.crt ./rentalhousing-local.crt
curl --cacert ./rentalhousing-local.crt https://localhost:8443/api/v1/listings/
rm ./rentalhousing-local.crt
```

Swagger UI is at `/api/v1/schema/swagger-ui/` and ReDoc at `/api/v1/schema/redoc/`.

**Existing data.** MySQL uses a new named volume. Compose leaves the previous `~/mysql` directory untouched. To migrate old data, export the database separately and test the migration on a copy. Invalid roles or duplicate listings with the same owner, city and address stop the migration. Resolve conflicts before retrying.

**Public deployment.** Configure your domain, a valid certificate and a trusted TLS proxy. Restrict `ALLOWED_HOSTS` to your hostnames. Keep Gunicorn accessible only through the proxy. With `TRUST_HTTPS_PROXY=true`, the proxy must set `X-Forwarded-Proto` itself and overwrite incoming values. For public domains, `SECURE_HSTS_INCLUDE_SUBDOMAINS` and `SECURE_HSTS_PRELOAD` are off by default. Review HTTPS coverage across all subdomains before opting in.

---

## 🔑 Authentication (JWT)

- For cookies, use `POST /api/v1/user/register/` or `POST /api/v1/user/login/`. In production, the access and refresh cookies use `Secure`, `HttpOnly` and `SameSite=Lax`. `POST /api/v1/user/logout/` clears both.
- For bearer tokens, `POST /api/v1/auth/login/` returns a token pair. Send the access token as `Authorization: Bearer <access_token>` and use `POST /api/v1/auth/refresh/` to refresh it.
- `GET /api/v1/user/me/` returns the signed-in user.

---

## 🧭 Key Endpoints (excerpt)

- **Listings**
  - `GET /api/v1/listings/?price_min=50&price_max=150&rooms_min=2&guests=3&has_kitchen=true&city=Berlin&ordering=-created_at`
  - `POST /api/v1/listings/` — create (role `lessor`)
- **Bookings**
  - `POST /api/v1/bookings/` — create (role `renter`)
  - `POST /api/v1/bookings/{id}/approve/` — approve (role `lessor`)
- **Reviews**
  - `POST /api/v1/reviews/` — create for completed booking
  - `POST /api/v1/reviews/{id}/moderate-validate/` — set `is_valid=true/false` (moderator/admin)
  - `POST /api/v1/reviews/{id}/owner-comment` — set `owner_comment` (listing owner/admin)
  - `GET  /api/v1/reviews/{id}/` — detail (mind the trailing slash)
- **Statistics**
  - `ListingView` is recorded when a listing page is viewed.
  - `ListingStats` recalculated from views & reviews.
  - `SearchQuery` stores performed searches (keywords + params).
  - `SearchQueryStats` aggregates keyword counts.

---

## 📊 Seeding / Recompute Stats

Management command (example):
```bash
# generate views & searches, then recompute aggregates
python manage.py seed_stats
```

Or call functions in shell:
```python
from your_app.management.commands.seed_stats import (
    seed_listing_views, seed_search_queries,
    recompute_search_query_stats, recompute_listing_stats,
)

seed_listing_views(50)
seed_search_queries(25)
recompute_search_query_stats()
recompute_listing_stats()
```

---

## 🧪 Testing

Create separate [test](compose.test.yaml) credentials once. Skip the first line if `.env.test` already exists. The last command removes only the `rentalhousing-qa` test environment.

```bash
python3 scripts/init_env.py --test
docker compose -p rentalhousing-qa --env-file .env.test -f compose.test.yaml run --build --rm tests
docker compose -p rentalhousing-qa --env-file .env.test -f compose.test.yaml down -v
```

For SQLite, follow the [local setup](README.md#lokal-mit-sqlite-starten) and run `DJANGO_ENV=dev python -m pytest -q tests` in the virtual environment.

---

## 🔧 Troubleshooting

- If authentication fails, use the same HTTPS host for login and subsequent requests. Include the trailing slash on each API path.
- If the app cannot reach MySQL, check `docker compose ps` and `docker compose logs db`. The app uses `db:3306` inside the Docker network.
- **Installing `mysqlclient` on macOS (Apple Silicon)**
  - `brew install mysql-client pkg-config` and set `PKG_CONFIG_PATH`, `LDFLAGS`, `CPPFLAGS`.

---

## 📜 License

BSD-3-Clause (see `LICENSE` if provided).

---

## 📫 Contact

Questions / PRs / feedback — open an issue or reach out via the repository.
