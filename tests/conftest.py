import pytest
from django.core.management import call_command

from .rental_api import RentalApi


@pytest.fixture
def api(live_server):
    """Run HTTP tests against pytest-django's server and its isolated test database."""
    call_command("setup_groups", verbosity=0)
    call_command("seed_users", verbosity=0)
    return RentalApi(f"{live_server.url}/api/v1")
