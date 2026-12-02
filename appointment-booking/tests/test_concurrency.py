"""Focused concurrency tests for the booking invariant."""

import threading
import time

from appointment_booking import (
    BookingService,
    ConflictError,
    InMemoryAppointmentStore,
)

START = "2026-12-07T09:00:00Z"


class SlowCheckStore(InMemoryAppointmentStore):
    """Sleeps inside the conflict check to widen the check-then-insert window.

    With correct locking the sleep is harmless. If the lock were removed,
    every thread would pass the check before anyone inserted, and this test
    would fail. (See docs/03_ai_use_record.md for the mutation check.)
    """

    def _find_conflict(self, provider_id, start, end):
        result = super()._find_conflict(provider_id, start, end)
        time.sleep(0.01)
        return result


def _run_threads(n, target):
    barrier = threading.Barrier(n)
    results = [None] * n

    def worker(i):
        barrier.wait()
        results[i] = target(i)

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(n)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=30)
    assert not any(t.is_alive() for t in threads), "worker thread hung"
    return results


def test_same_slot_exactly_one_winner():
    svc = BookingService(SlowCheckStore())

    def attempt(i):
        try:
            return svc.book("dr-a", f"cust-{i}", START, 30)
        except ConflictError:
            return None

    results = _run_threads(20, attempt)
    winners = [r for r in results if r is not None]
    assert len(winners) == 1
    assert svc.list_active_for_provider("dr-a") == winners


def test_concurrent_overlapping_requests_never_leave_overlaps():
    svc = BookingService(SlowCheckStore())
    starts = [
        "2026-12-07T09:00:00Z",
        "2026-12-07T09:10:00Z",
        "2026-12-07T09:20:00Z",
        "2026-12-07T09:30:00Z",
        "2026-12-07T09:40:00Z",
        "2026-12-07T09:50:00Z",
    ]

    def attempt(i):
        try:
            return svc.book("dr-a", f"cust-{i}", starts[i % len(starts)], 25)
        except ConflictError:
            return None

    _run_threads(18, attempt)
    active = svc.list_active_for_provider("dr-a")
    assert active, "at least one booking should succeed"
    for a, b in zip(active, active[1:]):
        assert a.end <= b.start, f"overlap: {a} and {b}"


def test_different_providers_all_succeed_concurrently():
    svc = BookingService(SlowCheckStore())
    results = _run_threads(10, lambda i: svc.book(f"dr-{i}", "c", START, 30))
    assert all(r is not None for r in results)


def test_concurrent_cancel_exactly_one_cancelled():
    svc = BookingService()
    appt = svc.book("dr-a", "c1", START, 30)
    results = _run_threads(10, lambda i: svc.cancel(appt.id))
    outcomes = sorted(r.outcome.value for r in results)
    assert outcomes.count("cancelled") == 1
    assert outcomes.count("already_cancelled") == 9
