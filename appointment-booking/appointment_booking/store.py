"""In-memory appointment store.

The store owns the booking invariant's atomicity: the "check for conflict"
and "insert" steps happen under a single lock, so two concurrent bookings for
the same slot cannot both succeed.
"""

from __future__ import annotations

import threading
from datetime import datetime
from typing import Dict, List, Optional

from .models import Appointment


class InMemoryAppointmentStore:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._by_id: Dict[str, Appointment] = {}

    # --- hook, overridable in tests to widen the race window -----------------
    def _find_conflict(
        self, provider_id: str, start: datetime, end: datetime
    ) -> Optional[Appointment]:
        for appt in self._by_id.values():
            if (
                appt.provider_id == provider_id
                and appt.is_active
                and appt.overlaps(start, end)
            ):
                return appt
        return None

    # --- public operations ---------------------------------------------------
    def add_if_free(self, appt: Appointment) -> Optional[Appointment]:
        """Atomically insert ``appt`` unless it conflicts.

        Returns None on success, or the conflicting active appointment (and
        stores nothing) on conflict.
        """
        with self._lock:
            conflict = self._find_conflict(appt.provider_id, appt.start, appt.end)
            if conflict is not None:
                return conflict
            self._by_id[appt.id] = appt
            return None

    def cancel(self, appointment_id: str) -> Optional[Appointment]:
        """Mark an appointment cancelled.

        Returns the appointment as it was *before* this call (so the caller can
        tell "newly cancelled" from "already cancelled"), or None if unknown.
        """
        with self._lock:
            existing = self._by_id.get(appointment_id)
            if existing is None:
                return None
            if existing.is_active:
                self._by_id[appointment_id] = existing.cancelled()
            return existing

    def get(self, appointment_id: str) -> Optional[Appointment]:
        with self._lock:
            return self._by_id.get(appointment_id)

    def list_for_provider(
        self, provider_id: str, active_only: bool = True
    ) -> List[Appointment]:
        with self._lock:
            items = [
                a
                for a in self._by_id.values()
                if a.provider_id == provider_id and (a.is_active or not active_only)
            ]
        return sorted(items, key=lambda a: a.start)

    def count(self) -> int:
        with self._lock:
            return len(self._by_id)
