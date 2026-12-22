import pytest

from apps.core.enums import Roles
from apps.listings.models import Listing


@pytest.fixture
def listings(db, django_user_model):
    owner = django_user_model.objects.create(username="host", email="host@example.test", role=Roles.LESSOR)
    for title, guests, cribs, active in (
        ("Small", 1, 2, True),
        ("Double", 2, 0, True),
        ("Family", 2, 1, True),
        ("Large", 4, 2, True),
        ("Hidden", 4, 2, False),
    ):
        Listing.objects.create(
            owner=owner, title=title, city="Berlin", location=title,
            guests_max=guests, baby_cribs_max=cribs, is_active=active,
        )


@pytest.mark.parametrize(("params", "expected"), [
    ({"guests": 2}, {"Double", "Family", "Large"}),
    ({"baby_cribs": 1}, {"Small", "Family", "Large"}),
    ({"guests": 2, "baby_cribs": 1}, {"Family", "Large"}),
    ({"guests": 5, "baby_cribs": 2}, set()),
    ({"baby_cribs": 0}, {"Small", "Double", "Family", "Large"}),
])
def test_public_listing_capacity_filters(client, listings, params, expected):
    response = client.get("/api/v1/listings/", params, secure=True)
    assert response.status_code == 200
    assert {row["title"] for row in response.json()["results"]} == expected


@pytest.mark.django_db
@pytest.mark.parametrize("field", ["guests", "baby_cribs"])
def test_invalid_capacity_filter(client, field):
    response = client.get("/api/v1/listings/", {field: "invalid"}, secure=True)
    assert response.status_code == 400
    assert field in response.json()
