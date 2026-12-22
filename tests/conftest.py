from urllib.parse import urlsplit

import pytest
from django.core.management import call_command

from .rental_api import RentalApi


@pytest.fixture
def api(request, transactional_db, settings):
    """Run HTTP tests against pytest-django's server and its isolated test database."""
    # The test server speaks plain HTTP. Set this before its middleware is built.
    settings.SECURE_SSL_REDIRECT = False
    settings.SECURE_SET_COOKIE = False
    live_server = request.getfixturevalue("live_server")
    settings.ALLOWED_HOSTS = [*settings.ALLOWED_HOSTS, urlsplit(live_server.url).hostname]
    call_command("setup_groups", verbosity=0)
    call_command("seed_users", verbosity=0)
    return RentalApi(f"{live_server.url}/api/v1")
