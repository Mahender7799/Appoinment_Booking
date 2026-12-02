"""Conflict-safe appointment booking and cancellation (UTC, in-memory)."""

from .errors import BookingError, ConflictError, ValidationError
from .models import Appointment, AppointmentStatus, CancelOutcome, CancelResult
from .service import BookingService
from .store import InMemoryAppointmentStore

__all__ = [
    "Appointment",
    "AppointmentStatus",
    "BookingError",
    "BookingService",
    "CancelOutcome",
    "CancelResult",
    "ConflictError",
    "InMemoryAppointmentStore",
    "ValidationError",
]
