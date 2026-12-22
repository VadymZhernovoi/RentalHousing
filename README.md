# RentalHousing – REST-API für die Wohnungsvermietung

**Deutsch** · [English](README.en.md) · [Русский](README.ru.md) · [OpenAPI-Schema](schema.yaml)

[![RentalHousing – API für Mietwohnungen mit Endpunkten für Inserate, Buchungen und Bewertungen](docs/rentalhousing-de.jpg)](docs/rentalhousing-de.jpg)

Mit RentalHousing können Vermieter Wohnungen inserieren und Buchungsanfragen bearbeiten. Mieter suchen nach passenden Angeboten, fragen ihren Wunschzeitraum an und bewerten nach der Abreise ihren Aufenthalt.

Ich habe das Backend im Rahmen meiner Weiterbildung bei ITCareerHub eigenständig entwickelt und als Abschlussprojekt auf Deutsch vorgestellt und verteidigt.

## Technischer Stack

| Bereich | Technologien und Einsatz |
| --- | --- |
| Backend | Python, Django 5.2 und Django REST Framework für die versionierte API unter `/api/v1/`. |
| Datenhaltung | SQLite für die lokale Entwicklung, MySQL 8.4 für die Konfiguration mit `DJANGO_ENV=prod`. |
| Anmeldung und Rechte | Simple JWT für Zugriffs- und Aktualisierungstoken. Django-Gruppen und Berechtigungsprüfungen regeln den Zugriff auf einzelne Objekte. |
| Suche | django-filter für Preis, Zimmerzahl und Lage. Die API unterstützt Textsuche, Sortierung und seitenweise Ausgabe. |
| API-Dokumentation | drf-spectacular erzeugt das OpenAPI-Schema für Swagger UI und ReDoc. |
| Bereitstellung | [Dockerfile](Dockerfile) mit Python 3.13 und Gunicorn. [Docker Compose](docker-compose.yaml) startet die API mit MySQL und Caddy für HTTPS. phpMyAdmin ist optional. |
| Qualitätssicherung | pytest, pytest-django und Requests für HTTP-Integrationstests. |

## Von der Anfrage zur bestätigten Buchung

Zwei Mieter fragen dieselbe Wohnung für den 10. bis 14. Mai und den 12. bis 16. Mai an. Beide Anfragen sind zunächst offen (`pending`). Bestätigt der Vermieter die erste Anfrage, erhält sie den Status `approved`. Da sich die Zeiträume überschneiden, setzt das System die zweite Anfrage auf `declined`.

Die [Buchungslogik](apps/bookings/views.py) prüft beim Bestätigen, ob bereits eine genehmigte Buchung für den Zeitraum vorliegt. Ein [Django-Signal](apps/bookings/signals.py) lehnt anschließend die übrigen offenen Anfragen ab, die sich mit der bestätigten Buchung überschneiden.

| Aktion | HTTP-Anfrage | Wer führt sie aus? |
| --- | --- | --- |
| Aktive Inserate durchsuchen | `GET /api/v1/listings/` | Auch ohne Anmeldung möglich |
| Buchung anfragen | `POST /api/v1/bookings/` | Mieter |
| Anfrage bestätigen | `POST /api/v1/bookings/{id}/approve/` | Vermieter der Wohnung |
| Aufenthalt abschließen | `POST /api/v1/bookings/{id}/completed/` | Vermieter nach der Abreise |
| Aufenthalt bewerten | `POST /api/v1/reviews/` | Mieter der gebuchten Wohnung |

Nur der Vermieter der jeweiligen Wohnung und Administratoren können auf Bewertungen antworten. Moderatoren können Bewertungen als gültig oder ungültig markieren. Die [Statistik](apps/statistics/views.py) zeigt unter anderem, nach welchen Begriffen häufig gesucht wird.

## Lokal mit SQLite starten

Für den Einstieg genügt Python 3.12 mit SQLite. Die folgenden Befehle für macOS und Linux lassen den nur für MySQL benötigten Treiber weg. Die [Abhängigkeiten](requirements.txt) bleiben im Repository unverändert.

```bash
git clone https://github.com/VadymZhernovoi/RentalHousing.git
cd RentalHousing
python3.12 -m venv .venv
source .venv/bin/activate
grep -v '^mysqlclient==' requirements.txt > .venv/requirements-dev.txt
python -m pip install -r .venv/requirements-dev.txt
export DJANGO_ENV=dev
python manage.py migrate
python manage.py setup_groups
python manage.py runserver 127.0.0.1:8000
```

Die interaktive Dokumentation ist unter `http://127.0.0.1:8000/api/v1/schema/swagger-ui/` erreichbar. ReDoc liegt unter `/api/v1/schema/redoc/`.

### Erste Abfrage

In einem zweiten Terminal nach Wohnungen mit mindestens zwei Zimmern und einem Preis bis 120 suchen. Die günstigsten Angebote erscheinen zuerst.

```bash
curl 'http://127.0.0.1:8000/api/v1/listings/?rooms_min=2&price_max=120&ordering=price&page_size=5'
```

Eine frische Datenbank liefert HTTP 200 mit einer leeren Trefferliste.

```json
{"count": 0, "next": null, "previous": null, "results": []}
```

Wer sich mit E-Mail-Adresse und Passwort über `POST /api/v1/auth/login/` anmeldet, erhält ein Tokenpaar. Für geschützte Anfragen wird das Zugriffstoken im Header `Authorization: Bearer <access_token>` übermittelt.

### Tests mit SQLite

Für die [Integrationstests](tests/) startet pytest-django einen lokalen HTTP-Server auf einem freien Port und legt Rollen und Testkonten in einer separaten Testdatenbank an. Die Tests lassen sich direkt im Projektverzeichnis starten.

```bash
source .venv/bin/activate
export DJANGO_ENV=dev
python -m pytest -q tests
```

## Mit Docker Compose und MySQL starten

Die Befehle im Projektverzeichnis ausführen. Die erste Zeile ist nur bei einer neuen Installation ohne `.env` nötig.

```bash
python3 scripts/init_env.py
docker compose up -d --build --wait
docker compose exec web python manage.py check --deploy --fail-level WARNING
```

Das [Skript](scripts/init_env.py) erzeugt einen zufälligen Django-Schlüssel und zwei Passwörter. Eine vorhandene `.env` bleibt unverändert. In diesem Fall eigene Werte für `SECRET_KEY`, `MYSQL_PASSWORD` und `MYSQL_ROOT_PASSWORD` prüfen oder ergänzen. `MYSQL_USER` und `MYSQL_DATABASE` sind optional. Die Zugangsdaten gehören nicht ins Repository.

[Compose](docker-compose.yaml) setzt `DJANGO_ENV=prod` und `MYSQL_HOST=db`. Sobald MySQL bereit ist, führt die Anwendung die Migrationen aus, legt fehlende Gruppen an und sammelt statische Dateien. Gunicorn und MySQL bleiben im Docker-Netz. Bei Bedarf startet `docker compose --profile tools up -d phpmyadmin` phpMyAdmin unter `http://localhost:8081`.

**Lokales HTTPS.** Caddy leitet `http://localhost:8000` auf `https://localhost:8443` um. Sind die Ports belegt, `HTTP_PORT` und `HTTPS_PORT` in `.env` anpassen und die gewählten Ports in den URLs verwenden. Für die erste Anfrage genügt eine temporäre Kopie des lokalen CA-Zertifikats. Sie gilt hier nur für den Aufruf von curl und muss nicht im System installiert werden.

```bash
docker compose cp proxy:/data/caddy/pki/authorities/local/root.crt ./rentalhousing-local.crt
curl --cacert ./rentalhousing-local.crt https://localhost:8443/api/v1/listings/
rm ./rentalhousing-local.crt
```

Swagger UI liegt unter `/api/v1/schema/swagger-ui/`, ReDoc unter `/api/v1/schema/redoc/`. Bei der Anmeldung über `POST /api/v1/user/login/` setzt der Server im Modus `prod` beide JWT-Cookies mit `Secure`, `HttpOnly` und `SameSite=Lax`. `POST /api/v1/user/logout/` löscht beide Cookies.

**Bestehende Daten.** MySQL verwendet ein neues benanntes Volume. Das frühere Verzeichnis `~/mysql` bleibt unberührt. Für einen Umzug die alte Datenbank separat exportieren und die Migration an einer Kopie prüfen. Die Migration stoppt bei ungültigen Rollen oder wenn derselbe Vermieter mehrere Inserate für dieselbe Adresse in derselben Stadt hat. Konflikte müssen vor einem erneuten Versuch geklärt werden.

**Öffentlicher Betrieb.** Eine eigene Domain mit gültigem Zertifikat und einen vertrauenswürdigen TLS-Proxy einrichten. `ALLOWED_HOSTS` auf die verwendeten Hostnamen beschränken. Gunicorn nur über den Proxy zugänglich machen. Bei `TRUST_HTTPS_PROXY=true` muss der Proxy `X-Forwarded-Proto` selbst setzen und eingehende Werte überschreiben. Für eine öffentliche Domain sind `SECURE_HSTS_INCLUDE_SUBDOMAINS` und `SECURE_HSTS_PRELOAD` standardmäßig deaktiviert. Aktivieren Sie diese Optionen erst nach Prüfung der HTTPS-Konfiguration aller Subdomains.

### Tests mit MySQL

Für die [Tests](compose.test.yaml) einmalig separate Schlüssel in `.env.test` erzeugen. Falls diese Datei bereits existiert, die erste Zeile überspringen. Der letzte Befehl entfernt nur die Testumgebung `rentalhousing-qa`.

```bash
python3 scripts/init_env.py --test
docker compose -p rentalhousing-qa --env-file .env.test -f compose.test.yaml run --build --rm tests
docker compose -p rentalhousing-qa --env-file .env.test -f compose.test.yaml down -v
```
