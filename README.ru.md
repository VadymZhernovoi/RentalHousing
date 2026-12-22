# RentalHousing — Django/DRF backend

Полнофункциональный бэкенд для сервиса аренды жилья: объявления, бронирования, отзывы, модерирование, фильтрация по параметрам и статистика. Проект разворачивается в Docker, использует MySQL, авторизацию через JWT (access/refresh, поддержка httpOnly cookies) и предоставляет Swagger-документацию.

---

## ✨ Основные возможности

- **Аутентификация и роли**
  - Вход по электронной почте и паролю.
  - JWT (access/refresh), поддержка httpOnly cookies.
  - Роли: `lessor` (арендодатель), `renter` (арендатор), `moderator` (модератор).
- **Объявления (Listings)**
  - CRUD, параметры: цена, комнаты, тип жилья, кол-во гостей, детские кроватки, кухня, парковка, питомцы, город/район.
  - Фильтры и сортировки:
    - `price_min/price_max` (>=, <=)
    - `rooms_min/rooms_max` (>=, <=)
    - `guests` → `max_guests__gte`
    - `baby_cribs` → `max_baby_crib__gte`
    - `has_kitchen`, `parking_available`, `pets_possible` (Choice/boolean)
    - `city`, `district`, `type_housing` (`iexact`)
    - Сортировка по `created_at`, `price`, `rooms`, `max_guests`.
  - Пагинация: **CursorPagination** (по умолчанию, 6 элементов/страница).
- **Бронирования (Bookings)**
  - Создание арендатором, последующее подтверждение арендодателем.
  - Статусы: `pending`, `approved`, `cancelled`, `completed`.
- **Отзывы (Reviews)**
  - Создать отзыв можно по завершённому бронированию.
  - Модерация (`is_valid`) доступна модераторам/админам.
  - Комментарий владельца (`owner_comment`) доступен арендодателю объявления.
- **Статистика**
  - `ListingView` — просмотры объявлений (user/session).
  - `ListingStats` — агрегаты по объявлению: `views_count`, `reviews_count`, `avg_rating`.
  - `SearchQuery` — фактические поисковые запросы (ключевые слова + JSON параметров).
  - `SearchQueryStats` — счётчики по ключевым словам.

---

## 🧱 Технологии

- **Python 3.12+/3.13**, **Django 5**, **Django REST Framework**
- **MySQL 8.4** (`mysqlclient`)
- **JWT**: `djangorestframework-simplejwt`
- **django-filter**, **drf-spectacular** (Swagger/Redoc)
- **Docker/Docker Compose**, **Gunicorn**, **Caddy**
- Тесты: **pytest / pytest-django**

---

## 🚀 Запуск через Docker Compose с MySQL

Выполните команды из корня репозитория. Если файл `.env` уже есть, пропустите первую строку.

```bash
python3 scripts/init_env.py
docker compose up -d --build --wait
docker compose exec web python manage.py check --deploy --fail-level WARNING
```

[Скрипт](scripts/init_env.py) генерирует случайный секретный ключ Django и два пароля. Если `.env` уже существует, скрипт оставит его без изменений. Проверьте, что в файле указаны ваши `SECRET_KEY`, `MYSQL_PASSWORD` и `MYSQL_ROOT_PASSWORD`. При необходимости задайте `MYSQL_USER` и `MYSQL_DATABASE`. Не добавляйте секреты в Git.

[Compose](docker-compose.yaml) задаёт `DJANGO_ENV=prod` и `MYSQL_HOST=db`. Когда MySQL готова, приложение выполняет миграции, создаёт недостающие группы и собирает статические файлы. Gunicorn и MySQL доступны внутри сети Docker. Чтобы открыть phpMyAdmin по адресу `http://localhost:8081`, выполните `docker compose --profile tools up -d phpmyadmin`.

**Локальный HTTPS.** Caddy перенаправляет запросы с `http://localhost:8000` на `https://localhost:8443`. Если порты заняты, задайте `HTTP_PORT` и `HTTPS_PORT` в `.env` и подставьте выбранные порты в адреса. Для первого запроса передайте curl временную копию корневого сертификата Caddy. Устанавливать сертификат в систему не нужно.

```bash
docker compose cp proxy:/data/caddy/pki/authorities/local/root.crt ./rentalhousing-local.crt
curl --cacert ./rentalhousing-local.crt https://localhost:8443/api/v1/listings/
rm ./rentalhousing-local.crt
```

Swagger UI доступен по пути `/api/v1/schema/swagger-ui/`, ReDoc — `/api/v1/schema/redoc/`.

**Существующие данные.** MySQL использует новый именованный том. Прежняя папка `~/mysql` остаётся без изменений. Для переноса данных отдельно экспортируйте старую базу и проверьте миграции на копии. Если в базе есть недопустимые роли или дубли объявлений с тем же владельцем, городом и адресом, миграция остановится. Устраните конфликты перед повторным запуском.

**Публичный сервер.** Настройте собственный домен, действующий сертификат и доверенный обратный прокси с TLS. В `ALLOWED_HOSTS` укажите только нужные имена хостов. Оставьте доступ к Gunicorn только через прокси. При `TRUST_HTTPS_PROXY=true` прокси должен сам задавать `X-Forwarded-Proto` и перезаписывать входящие значения. Для публичного домена `SECURE_HSTS_INCLUDE_SUBDOMAINS` и `SECURE_HSTS_PRELOAD` по умолчанию выключены. Перед их включением проверьте HTTPS на всех поддоменах.

---

## 🔑 Аутентификация (JWT)

- При регистрации через `POST /api/v1/user/register/` и входе через `POST /api/v1/user/login/` сервер устанавливает cookie для обоих токенов. В режиме `prod` они получают флаги `Secure`, `HttpOnly` и `SameSite=Lax`. Запрос `POST /api/v1/user/logout/` удаляет оба файла cookie.
- Для входа по токену используйте `POST /api/v1/auth/login/`. В ответе придёт пара токенов. Передавайте токен доступа в заголовке `Authorization: Bearer <access_token>`, для обновления используйте `POST /api/v1/auth/refresh/`.
- Запрос `GET /api/v1/user/me/` возвращает данные текущего пользователя.

---

## 🧭 Основные эндпоинты (выписка)

- **Listings**
  - `GET /api/v1/listings/?price_min=50&price_max=150&rooms_min=2&guests=3&has_kitchen=true&city=Berlin&ordering=-created_at`
  - `POST /api/v1/listings/` — создать объявление (роль `lessor`)
- **Bookings**
  - `POST /api/v1/bookings/` — создать бронирование (роль `renter`)
  - `POST /api/v1/bookings/{id}/approve/` — подтвердить (роль `lessor`)
- **Reviews**
  - `POST /api/v1/reviews/` — создать отзыв по завершённой броне
  - `POST /api/v1/reviews/{id}/moderate-validate/` — модерация (`is_valid=true/false`, роль `moderator/admin`)
  - `POST /api/v1/reviews/{id}/owner-comment` — комментарий владельца (владелец listing или admin)
  - `GET  /api/v1/reviews/{id}/` — детальный просмотр (не забудьте `/` на конце)
- **Статистика**
  - `ListingView` создаётся при показе карточки объявления.
  - `ListingStats` пересчитывается по просмотрам и отзывам.
  - `SearchQuery` сохраняет поисковые запросы (keywords + params).
  - `SearchQueryStats` агрегирует `keywords → count`.

---

## 📊 Наполнение и пересчёт статистики

Готовая команда-сидер (пример):

```bash
# создать N просмотров и поисковых запросов, затем пересчитать агрегаты
python manage.py seed_stats
```

Можно вызывать функции точечно (через Django shell):
```python
from your_app.management.commands.seed_stats import (
    seed_listing_views, seed_search_queries,
    recompute_search_query_stats, recompute_listing_stats,
)

seed_listing_views(n=50)
seed_search_queries(n=25)
recompute_search_query_stats()
recompute_listing_stats()
```

---

## 🧪 Тестирование

Для [тестов](compose.test.yaml) один раз создайте отдельные ключи. Если `.env.test` уже существует, пропустите первую строку. Последняя команда удаляет только тестовое окружение `rentalhousing-qa`.

```bash
python3 scripts/init_env.py --test
docker compose -p rentalhousing-qa --env-file .env.test -f compose.test.yaml run --build --rm tests
docker compose -p rentalhousing-qa --env-file .env.test -f compose.test.yaml down -v
```

Для SQLite выполните [локальную настройку](README.md#lokal-mit-sqlite-starten), затем запустите `DJANGO_ENV=dev python -m pytest -q tests` в виртуальном окружении.

---

## 🔧 Устранение неполадок

- Если вход не работает, проверьте, что все запросы идут на один и тот же хост по HTTPS. Сохраняйте завершающий слеш в адресах API.
- Если нет подключения к MySQL, проверьте `docker compose ps` и `docker compose logs db`. В сети Docker приложение использует адрес `db:3306`.
- **Установка `mysqlclient` на macOS (M1/M2)**
  - `brew install mysql-client pkg-config` и выставить `PKG_CONFIG_PATH`, `LDFLAGS`, `CPPFLAGS`.

---

## 📜 Лицензия

BSD-3-Clause (см. LICENSE, если приложено).

---

## 📫 Контакты

Вопросы/PR/обратная связь — создавайте issue или пишите в репозиторий проекта.
