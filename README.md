# RentalHousing – REST-API für die Wohnungsvermietung

**Deutsch** · [English](README.en.md) · [Русский](README.ru.md) · [OpenAPI-Schema](schema.yaml)

[![RentalHousing – API für Mietwohnungen mit Endpunkten für Inserate, Buchungen und Bewertungen](docs/rentalhousing-de.jpg)](docs/rentalhousing-de.jpg)

Mit RentalHousing können Vermieter Wohnungen inserieren und Buchungsanfragen bearbeiten. Mieter suchen nach passenden Angeboten, fragen ihren Wunschzeitraum an und bewerten nach der Abreise ihren Aufenthalt.

Ich habe das Backend im Rahmen meiner Weiterbildung bei ITCareerHub eigenständig entwickelt und als Abschlussprojekt auf Deutsch vorgestellt und verteidigt.

## Technischer Stack

| Bereich | Technologien und Einsatz |
| --- | --- |
| Backend | Python, Django 5.2 und Django REST Framework für die versionierte API unter `/api/v1/`. |
| Datenhaltung | SQLite für die lokale Entwicklung, MySQL für die Konfiguration mit `DJANGO_ENV=prod`. |
| Anmeldung und Rechte | Simple JWT für Zugriffs- und Aktualisierungstoken. Django-Gruppen und Berechtigungsprüfungen regeln den Zugriff auf einzelne Objekte. |
| Suche | django-filter für Preis, Zimmerzahl und Lage. Die API unterstützt Textsuche, Sortierung und seitenweise Ausgabe. |
| API-Dokumentation | drf-spectacular erzeugt das OpenAPI-Schema für Swagger UI und ReDoc. |
| Bereitstellung | [Dockerfile](Dockerfile) mit Python 3.13 und Gunicorn. [Docker Compose](docker-compose.yaml) definiert die Dienste für die API, MySQL und phpMyAdmin. |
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

## Lokal starten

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

### Integrationstests

Für die [Integrationstests](tests/) startet pytest-django einen lokalen HTTP-Server auf einem freien Port und legt Rollen und Testkonten in einer separaten Testdatenbank an. Die Tests lassen sich direkt im Projektverzeichnis starten.

```bash
source .venv/bin/activate
export DJANGO_ENV=dev
python -m pytest -q tests
```
