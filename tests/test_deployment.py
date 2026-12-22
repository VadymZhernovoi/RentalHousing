import pytest
from django.db import connection


@pytest.mark.django_db
def test_database_and_transport(settings, client):
    if settings.ENV == "dev":
        assert connection.vendor == "sqlite"
        assert not settings.SECURE_SSL_REDIRECT
        assert not settings.SECURE_SET_COOKIE
        return

    assert connection.vendor == "mysql"
    assert settings.SESSION_COOKIE_SECURE and settings.CSRF_COOKIE_SECURE
    assert settings.SECURE_SET_COOKIE and settings.SECURE_SSL_REDIRECT
    assert settings.SECURE_HSTS_SECONDS > 0
    path = "/api/v1/listings/"
    redirect = client.get(path)
    assert redirect.status_code == 301
    assert redirect["Location"] == f"https://testserver{path}"
    secure = client.get(path, secure=True)
    assert secure.status_code == 200
    assert secure["Strict-Transport-Security"].startswith(f"max-age={settings.SECURE_HSTS_SECONDS}")


@pytest.mark.django_db
def test_group_setup_preserves_existing_permissions():
    from django.contrib.auth.models import Group
    from django.core.management import call_command

    group = Group.objects.create(name="renter")
    call_command("setup_groups", missing_only=True)
    assert not group.permissions.exists()
    assert Group.objects.get(name="lessor").permissions.exists()
