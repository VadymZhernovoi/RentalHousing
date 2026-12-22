import pytest
from django.db import IntegrityError, transaction

from apps.core.enums import Roles
from apps.listings.models import Listing


pytestmark = pytest.mark.django_db


def test_listing_address_unique_per_owner_and_city(django_user_model):
    owner = django_user_model.objects.create(username="one", email="one@example.test", role=Roles.LESSOR)
    other = django_user_model.objects.create(username="two", email="two@example.test", role=Roles.LESSOR)
    address = {"city": "Berlin", "location": "Parkweg 1"}
    Listing.objects.create(owner=owner, title="Original", **address)

    with pytest.raises(IntegrityError), transaction.atomic():
        Listing.objects.create(owner=owner, title="Duplicate", **address)

    Listing.objects.create(owner=other, title="Other owner", **address)
    Listing.objects.create(owner=owner, title="Other city", city="Potsdam", location=address["location"])
    Listing.objects.create(owner=owner, title="Other address", city=address["city"], location="Parkweg 2")
    assert Listing.objects.filter(owner=owner, **address).count() == 1


@pytest.mark.parametrize("role", ["", "unknown", "RENTER", "rénter", "lessor "])
def test_invalid_role_rejected_by_database(django_user_model, role):
    user = django_user_model.objects.create(username="guest", email="guest@example.test", role=Roles.RENTER)
    with pytest.raises(IntegrityError), transaction.atomic():
        django_user_model.objects.filter(pk=user.pk).update(role=role)
    user.refresh_from_db()
    assert user.role == Roles.RENTER


def test_superuser_created_without_explicit_role(django_user_model):
    user = django_user_model.objects.create_superuser(username="admin", email="admin@example.test")
    user.refresh_from_db()
    assert user.is_superuser and user.is_staff and user.role == Roles.ADMIN
