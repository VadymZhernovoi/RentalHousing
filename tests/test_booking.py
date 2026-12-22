import pytest
from datetime import date, timedelta

from apps.core.enums import Availability, StatusBooking
from .rental_api import future_time, past_time, create_pending_booking, create_listing_as_lessor

pytestmark = pytest.mark.integration


def test_create_and_approve_declines_overlapping_pending(api):
    start1, end1, days = future_time()
    lessor, listing_id = create_listing_as_lessor(
        api,
        span_days_min=days,
        span_days_max=days+30,
        guests_max=4,
    )
    renter = api.as_user("renter1")

    # make two intersecting PENDING
    start2, end2 = (date.fromisoformat(start1) + timedelta(days=1), date.fromisoformat(end1) + timedelta(days=1))
    start2, end2 = str(start2), str(end2)
    booking1_id = create_pending_booking(renter, listing_id, start1, end1, guests=3)
    booking2_id = create_pending_booking(renter, listing_id, start2, end2, guests=2)

    # lessor approves the first
    appr = lessor.approve_booking(booking1_id)
    assert appr["status"] == StatusBooking.APPROVED
    # the second one should become a DECLINED signal
    booking2 = renter.get_booking(booking2_id)
    assert booking2.status_code == 200, booking2.text
    assert booking2.json()["status"] == StatusBooking.DECLINED


def test_cancelled_by_renter_before_deadline(api):
    start, end, days = future_time()
    lessor, listing_id = create_listing_as_lessor(
        api,
        span_days_min=days,
        span_days_max=days+10,
        guests_max=3
    )
    renter = api.as_user("renter1")

    # cancellation window is open (starts in offset days)
    booking_id = create_pending_booking(renter, listing_id, start, end)
    response = renter.cancel_booking(booking_id)
    assert response.status_code == 200, response.text
    assert response.json()["status"] == StatusBooking.CANCELLED


def test_not_owner_forbid_approve(api):
    start, end, days = future_time()
    lessor, listing_id = create_listing_as_lessor(
        api,
        span_days_min=days,
        span_days_max=days+10,
        guests_max=3
    )
    # renter makes pending
    renter = api.as_user("renter1")
    booking_id = create_pending_booking(renter, listing_id, start, end)
    # The renter can see this booking, but cannot approve it.
    url = f"{api.base_url}/bookings/{booking_id}/approve/"
    resp = renter.sess.post(url)
    assert resp.status_code == 403, resp.text

    # The other lessor cannot even see this booking.
    other_lessor = api.as_user("lessor2")
    resp = other_lessor.sess.post(url)
    assert resp.status_code == 404, resp.text
    unchanged = renter.get_booking(booking_id)
    assert unchanged.status_code == 200, unchanged.text
    assert unchanged.json()["status"] == StatusBooking.PENDING


def test_cannot_create_booking_in_the_past(api):
    start, end, days = past_time()
    _, listing_id = create_listing_as_lessor(
        api,
        span_days_min=days, span_days_max=days + 1
    )
    renter = api.as_user("renter1")
    response = renter.sess.post(
        f"{api.base_url}/bookings/",
        json={"listing": listing_id, "start_date": start, "end_date": end},
    )
    assert response.status_code == 400, response.text
    assert "start_date" in response.json()


def test_create_blocked_when_overlap_with_approved(api):
    start, end, days = future_time()
    lessor, listing_id = create_listing_as_lessor(
        api,
        span_days_min=days,
        span_days_max=days+10,
        guests_max=3
    )
    renter = api.as_user("renter1")

    # first pending
    booking1_id = create_pending_booking(renter, listing_id, start, end)
    # approve it
    appr = lessor.approve_booking(booking1_id)
    assert appr["status"] == StatusBooking.APPROVED
    # attempt to create another intersecting one → expect 400/409
    start2, end2 = (date.fromisoformat(start) + timedelta(days=1), date.fromisoformat(end) + timedelta(days=1))
    start2, end2 = str(start2), str(end2)
    payload = {"listing": str(listing_id), "start_date": start2, "end_date": end2, "guests": 2}
    resp = renter.sess.post(f"{api.base_url}/bookings/", json=payload)
    assert resp.status_code in (400, 409), resp.text


def test_decline_pending_by_lessor(api):
    start, end, days = future_time()
    lessor, listing_id = create_listing_as_lessor(
        api,
        span_days_min=days,
        span_days_max=days+10,
    )
    renter = api.as_user("renter1")
    booking_id = create_pending_booking(renter, listing_id, start, end)

    renter = lessor.decline_booking(booking_id)
    assert renter["status"] == StatusBooking.DECLINED


def test_checking_excess_quests_max(api):
    start, end, days = future_time()
    lessor, listing_id = create_listing_as_lessor(
        api,
        span_days_min=days,
        span_days_max=days+10,
        guests_max=3,
    )
    # renter makes pending
    renter = api.as_user("renter1")
    payload = {"listing": str(listing_id), "start_date": start, "end_date": end, "guests": 4}
    resp = renter.sess.post(f"{api.base_url}/bookings/", json=payload)
    assert resp.status_code in (400, 409), resp.text


def test_checking_excess_baby_cribs_max(api):
    start, end, days = future_time()
    lessor, listing_id = create_listing_as_lessor(
        api,
        span_days_min=days,
        span_days_max=days+10,
        baby_cribs_max=3
    )
    # renter makes pending
    renter = api.as_user("renter1")
    payload = {"listing": str(listing_id), "start_date": start, "end_date": end, "baby_cribs": 4}
    resp = renter.sess.post(f"{api.base_url}/bookings/", json=payload)
    assert resp.status_code in (400, 409), resp.text


def test_checking_unavailability_kitchen(api):
    start, end, days = future_time()
    lessor, listing_id = create_listing_as_lessor(
        api,
        span_days_min=days,
        span_days_max=days+10,
        has_kitchen=Availability.NO
    )
    # renter makes pending
    renter = api.as_user("renter1")
    payload = {"listing": str(listing_id), "start_date": start, "end_date": end, "kitchen_needed": Availability.YES}
    resp = renter.sess.post(f"{api.base_url}/bookings/", json=payload)
    assert resp.status_code in (400, 409), resp.text


def test_checking_unavailability_parken(api):
    start, end, days = future_time()
    lessor, listing_id = create_listing_as_lessor(
        api,
        span_days_min=days,
        span_days_max=days+10,
        parking_available=Availability.NO
    )
    # renter makes pending
    renter = api.as_user("renter1")
    payload = {"listing": str(listing_id), "start_date": start, "end_date": end, "parking_needed": Availability.YES}
    resp = renter.sess.post(f"{api.base_url}/bookings/", json=payload)
    assert resp.status_code in (400, 409), resp.text


def test_checking_impossible_pets(api):
    start, end, days = future_time()
    lessor, listing_id = create_listing_as_lessor(
        api,
        span_days_min=days,
        span_days_max=days+10,
        pets_possible=Availability.NO
    )
    # renter makes pending
    renter = api.as_user("renter1")
    payload = {"listing": str(listing_id), "start_date": start, "end_date": end, "pets": Availability.YES}
    resp = renter.sess.post(f"{api.base_url}/bookings/", json=payload)
    assert resp.status_code in (400, 409), resp.text
