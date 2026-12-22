import pytest

from apps.bookings.models import Booking
from apps.core.enums import StatusBooking
from apps.reviews.models import Review
from .rental_api import create_listing_as_lessor, create_pending_booking, future_time, past_time

pytestmark = pytest.mark.integration


@pytest.fixture
def approved_stay(api):
    start, end, days = future_time()
    lessor, listing_id = create_listing_as_lessor(
        api, span_days_min=days, span_days_max=days + 30, guests_max=4,
    )
    renter = api.as_user("renter1")
    booking_id = create_pending_booking(renter, listing_id, start, end, guests=2)
    approved = lessor.approve_booking(booking_id)
    assert approved["status"] == StatusBooking.APPROVED
    return lessor, renter, booking_id


@pytest.fixture
def completed_stay(approved_stay):
    lessor, renter, booking_id = approved_stay
    # Simulate the passage of time only in the isolated test DB. The API still
    # rejects backdated bookings and checks the checkout date on completion.
    start, end, _ = past_time()
    Booking.objects.filter(pk=booking_id).update(start_date=start, end_date=end)
    response = lessor.sess.post(f"{lessor.base_url}/bookings/{booking_id}/completed/")
    assert response.status_code == 200, response.text
    assert response.json()["status"] == StatusBooking.COMPLETED
    return lessor, renter, booking_id


@pytest.fixture
def published_review(completed_stay):
    lessor, renter, booking_id = completed_stay
    response = renter.create_review(booking_id, rating=5, comment="Nice stay")
    assert response.status_code == 201, response.text
    return lessor, renter, response.json()["id"]


def test_review_create_forbidden_before_completed(approved_stay):
    _, renter, booking_id = approved_stay
    response = renter.create_review(booking_id, rating=5, comment="Too early")
    assert response.status_code == 400, response.text


def test_owner_cannot_create_review_for_foreign_booking(completed_stay):
    lessor, _, booking_id = completed_stay
    response = lessor.create_review(booking_id, rating=5, comment="My own listing")
    assert response.status_code in (400, 403), response.text


def test_owner_comment_only_for_listing_owner(published_review):
    lessor, _, review_id = published_review
    reply = "Thanks for your feedback!"
    response = lessor.owner_comment_review(review_id, reply)
    assert response.status_code == 200, response.text
    assert response.json()["owner_comment"] == reply


@pytest.mark.parametrize("username", ["lessor2", "renter1", "mod1"])
def test_non_owner_cannot_overwrite_owner_reply(api, published_review, username):
    lessor, _, review_id = published_review
    reply = "The original reply"
    saved = lessor.owner_comment_review(review_id, reply)
    assert saved.status_code == 200, saved.text

    response = api.as_user(username).owner_comment_review(review_id, "Replacement")
    assert response.status_code == 403, response.text
    assert Review.objects.get(pk=review_id).owner_comment == reply


def test_admin_can_reply_to_review(api, published_review):
    _, _, review_id = published_review
    response = api.as_user("admin").owner_comment_review(review_id, "Admin reply")
    assert response.status_code == 200, response.text
    assert Review.objects.get(pk=review_id).owner_comment == "Admin reply"


def test_renter_cannot_moderate_review(published_review):
    _, renter, review_id = published_review
    response = renter.moderate_review(review_id, is_valid=False)
    assert response.status_code == 403, response.text


def test_moderator_can_invalidate_review(api, published_review):
    lessor, _, review_id = published_review
    moderator = api.as_user("mod1")
    response = moderator.moderate_review(review_id, is_valid=False)
    assert response.status_code == 200, response.text

    saved = lessor.sess.get(f"{lessor.base_url}/reviews/{review_id}/")
    assert saved.status_code == 200, saved.text
    assert saved.json()["is_valid"] is False
