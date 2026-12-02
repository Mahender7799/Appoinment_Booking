from datetime import datetime, timedelta, timezone

import pytest

from appointment_booking import (
    BookingService,
    CancelOutcome,
    ConflictError,
    ValidationError,
)

T0 = "2026-12-07T09:00:00Z"


@pytest.fixture
def svc():
    return BookingService()


def book(svc, provider="dr-a", customer="c1", start=T0, minutes=30):
    return svc.book(provider, customer, start, minutes)


# --- 1. successful booking ---------------------------------------------------
def test_successful_booking(svc):
    appt = book(svc)
    assert appt.provider_id == "dr-a"
    assert appt.start == datetime(2026, 12, 7, 9, 0, tzinfo=timezone.utc)
    assert appt.end == datetime(2026, 12, 7, 9, 30, tzinfo=timezone.utc)
    assert svc.get(appt.id) == appt
    assert svc.list_active_for_provider("dr-a") == [appt]


def test_accepts_aware_utc_datetime(svc):
    start = datetime(2026, 12, 7, 9, 0, tzinfo=timezone.utc)
    assert book(svc, start=start).start == start


# --- 2. same-provider overlap ------------------------------------------------
@pytest.mark.parametrize(
    "start,minutes",
    [
        ("2026-12-07T09:00:00Z", 30),  # identical
        ("2026-12-07T09:15:00Z", 30),  # overlaps tail
        ("2026-12-07T08:45:00Z", 30),  # overlaps head
        ("2026-12-07T09:10:00Z", 5),  # contained inside
        ("2026-12-07T08:00:00Z", 180),  # contains existing
    ],
)
def test_same_provider_overlap_rejected(svc, start, minutes):
    book(svc)
    with pytest.raises(ConflictError):
        book(svc, customer="c2", start=start, minutes=minutes)
    assert len(svc.list_active_for_provider("dr-a")) == 1


# --- 3. adjacency ------------------------------------------------------------
def test_adjacent_after_allowed(svc):
    book(svc)  # 09:00-09:30
    book(svc, start="2026-12-07T09:30:00Z")  # starts exactly at end
    assert len(svc.list_active_for_provider("dr-a")) == 2


def test_adjacent_before_allowed(svc):
    book(svc)  # 09:00-09:30
    book(svc, start="2026-12-07T08:30:00Z")  # ends exactly at start
    assert len(svc.list_active_for_provider("dr-a")) == 2


def test_one_minute_overlap_is_rejected(svc):
    book(svc)
    with pytest.raises(ConflictError):
        book(svc, start="2026-12-07T09:29:00Z")


# --- 4. different providers --------------------------------------------------
def test_different_providers_do_not_conflict(svc):
    book(svc, provider="dr-a")
    book(svc, provider="dr-b")  # same time, different provider
    assert len(svc.list_active_for_provider("dr-a")) == 1
    assert len(svc.list_active_for_provider("dr-b")) == 1


# --- 5. cancellation ---------------------------------------------------------
def test_cancel_frees_the_slot(svc):
    first = book(svc)
    result = svc.cancel(first.id)
    assert result.outcome is CancelOutcome.CANCELLED and result.ok
    assert svc.list_active_for_provider("dr-a") == []
    again = book(svc, customer="c2")  # same slot now bookable
    assert again.id != first.id


def test_cancel_unknown_id(svc):
    result = svc.cancel("does-not-exist")
    assert result.outcome is CancelOutcome.NOT_FOUND and not result.ok


def test_cancel_twice(svc):
    appt = book(svc)
    svc.cancel(appt.id)
    result = svc.cancel(appt.id)
    assert result.outcome is CancelOutcome.ALREADY_CANCELLED and not result.ok


def test_double_cancel_does_not_cancel_the_replacement(svc):
    first = book(svc)
    svc.cancel(first.id)
    second = book(svc, customer="c2")
    svc.cancel(first.id)  # stale id must not touch the new booking
    assert svc.get(second.id).is_active
    with pytest.raises(ConflictError):
        book(svc, customer="c3")


# --- 6. invalid input leaves store unchanged ----------------------------------
@pytest.mark.parametrize(
    "kwargs",
    [
        dict(start="not-a-date"),
        dict(start="2026-12-07 09:00"),  # naive
        dict(start="2026-12-07T09:00:00+05:30"),  # non-UTC offset
        dict(start=datetime(2026, 12, 7, 9, 0)),  # naive datetime
        dict(start=None),
        dict(start=12345),
        dict(minutes=0),
        dict(minutes=-15),
        dict(minutes=True),
        dict(minutes=1.5),
        dict(minutes="30"),
        dict(minutes=None),
        dict(minutes=10**12),  # overflows datetime range
        dict(provider=None),
        dict(provider=""),
        dict(provider="   "),
        dict(customer=None),
        dict(customer=""),
    ],
)
def test_invalid_input_rejected_without_side_effects(svc, kwargs):
    existing = book(svc)
    before = svc.list_active_for_provider("dr-a")
    with pytest.raises(ValidationError):
        book(svc, **kwargs)
    assert svc.list_active_for_provider("dr-a") == before == [existing]
    assert svc._store.count() == 1


@pytest.mark.parametrize("bad_id", [None, "", "  ", 42])
def test_cancel_with_missing_identifier_rejected(svc, bad_id):
    existing = book(svc)
    with pytest.raises(ValidationError):
        svc.cancel(bad_id)
    assert svc.get(existing.id).is_active
