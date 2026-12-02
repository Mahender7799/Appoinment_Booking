"""Exceptions raised by the booking service."""


class BookingError(Exception):
    """Base class for all booking errors."""


class ValidationError(BookingError):
    """Input was invalid (bad timestamp, non-positive duration, missing id).

    Raised *before* any stored data is touched, so a ValidationError never
    changes stored bookings.
    """


class ConflictError(BookingError):
    """The requested interval overlaps an active appointment for the provider."""

    def __init__(self, provider_id: str, conflicting_appointment_id: str):
        self.provider_id = provider_id
        self.conflicting_appointment_id = conflicting_appointment_id
        super().__init__(
            f"Provider {provider_id!r} already has an active appointment "
            f"({conflicting_appointment_id}) overlapping the requested time."
        )
