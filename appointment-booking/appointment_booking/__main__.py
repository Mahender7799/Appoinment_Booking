"""Small scripted demo: python -m appointment_booking

The store is in-memory, so state lasts only for this run.
"""

from . import BookingService, ConflictError, ValidationError


def main() -> None:
    svc = BookingService()

    first = svc.book("dr-a", "cust-1", "2026-12-07T09:00:00Z", 30)
    print("Booked:", first.id, first.start.isoformat(), "->", first.end.isoformat())

    for label, args in [
        ("overlap", ("dr-a", "cust-2", "2026-12-07T09:15:00Z", 30)),
        ("adjacent", ("dr-a", "cust-2", "2026-12-07T09:30:00Z", 30)),
        ("other provider", ("dr-b", "cust-2", "2026-12-07T09:00:00Z", 30)),
        ("bad duration", ("dr-a", "cust-2", "2026-12-07T10:00:00Z", 0)),
    ]:
        try:
            appt = svc.book(*args)
            print(f"{label}: booked {appt.id}")
        except (ConflictError, ValidationError) as exc:
            print(f"{label}: rejected - {exc}")

    print("Cancel:", svc.cancel(first.id).message)
    print("Cancel again:", svc.cancel(first.id).message)
    print("Cancel unknown:", svc.cancel("nope").message)

    again = svc.book("dr-a", "cust-3", "2026-12-07T09:00:00Z", 30)
    print("Rebooked cancelled slot:", again.id)


if __name__ == "__main__":
    main()
