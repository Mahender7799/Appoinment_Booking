"""Booking service: validation + orchestration over the store."""

from __future__ import annotations

import uuid
from typing import Any, List, Optional

from .errors import ConflictError
from .models import Appointment, CancelOutcome, CancelResult
from .store import InMemoryAppointmentStore
from .validation import (
    compute_end,
    parse_duration_minutes,
    parse_utc,
    require_id,
)


class BookingService:
    def __init__(self, store: Optional[InMemoryAppointmentStore] = None) -> None:
        self._store = store if store is not None else InMemoryAppointmentStore()

    def book(
        self,
        provider_id: Any,
        customer_id: Any,
        start: Any,
        duration_minutes: Any,
    ) -> Appointment:
        """Book [start, start + duration) for a provider.

        Raises:
            ValidationError: invalid input; nothing is stored.
            ConflictError: overlaps an active appointment for the same
                provider; nothing is stored.
        """
        # 1. Validate everything first. No store access happens before this
        #    completes, so invalid input can never change stored bookings.
        provider = require_id(provider_id, "provider_id")
        customer = require_id(customer_id, "customer_id")
        start_utc = parse_utc(start, "start")
        minutes = parse_duration_minutes(duration_minutes)
        end_utc = compute_end(start_utc, minutes)

        # 2. Atomic check-and-insert.
        appt = Appointment(
            id=str(uuid.uuid4()),
            provider_id=provider,
            customer_id=customer,
            start=start_utc,
            end=end_utc,
        )
        conflict = self._store.add_if_free(appt)
        if conflict is not None:
            raise ConflictError(provider, conflict.id)
        return appt

    def cancel(self, appointment_id: Any) -> CancelResult:
        """Cancel an appointment. Never raises for unknown/cancelled ids.

        Raises:
            ValidationError: only if the identifier itself is missing/blank.
        """
        appt_id = require_id(appointment_id, "appointment_id")
        previous = self._store.cancel(appt_id)
        if previous is None:
            return CancelResult(
                CancelOutcome.NOT_FOUND, appt_id, "No appointment with that id."
            )
        if not previous.is_active:
            return CancelResult(
                CancelOutcome.ALREADY_CANCELLED,
                appt_id,
                "Appointment was already cancelled.",
            )
        return CancelResult(CancelOutcome.CANCELLED, appt_id, "Appointment cancelled.")

    def get(self, appointment_id: str) -> Optional[Appointment]:
        return self._store.get(appointment_id)

    def list_active_for_provider(self, provider_id: str) -> List[Appointment]:
        return self._store.list_for_provider(require_id(provider_id, "provider_id"))
