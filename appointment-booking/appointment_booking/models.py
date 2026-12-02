"""Domain models. All timestamps are timezone-aware UTC datetimes."""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime
from enum import Enum


class AppointmentStatus(str, Enum):
    ACTIVE = "active"
    CANCELLED = "cancelled"


class CancelOutcome(str, Enum):
    """Result of a cancellation attempt."""

    CANCELLED = "cancelled"
    NOT_FOUND = "not_found"
    ALREADY_CANCELLED = "already_cancelled"


@dataclass(frozen=True)
class Appointment:
    """An appointment occupying the half-open interval [start, end)."""

    id: str
    provider_id: str
    customer_id: str
    start: datetime  # UTC, inclusive
    end: datetime  # UTC, exclusive
    status: AppointmentStatus = AppointmentStatus.ACTIVE

    @property
    def is_active(self) -> bool:
        return self.status is AppointmentStatus.ACTIVE

    def overlaps(self, start: datetime, end: datetime) -> bool:
        """Half-open interval overlap: touching endpoints do NOT overlap."""
        return self.start < end and start < self.end

    def cancelled(self) -> "Appointment":
        return replace(self, status=AppointmentStatus.CANCELLED)


@dataclass(frozen=True)
class CancelResult:
    outcome: CancelOutcome
    appointment_id: str
    message: str

    @property
    def ok(self) -> bool:
        return self.outcome is CancelOutcome.CANCELLED
