"""Input validation. Pure functions, no access to stored data."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from .errors import ValidationError


def require_id(value: Any, field: str) -> str:
    """Return a stripped non-empty string identifier or raise ValidationError."""
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{field} is required and must be a non-empty string")
    return value.strip()


def parse_utc(value: Any, field: str) -> datetime:
    """Parse a UTC timestamp.

    Accepts a timezone-aware ``datetime`` or an ISO 8601 string. The value must
    carry an explicit UTC offset (``Z`` or ``+00:00``). Naive timestamps and
    non-UTC offsets are rejected rather than guessed at.
    """
    if isinstance(value, str):
        text = value.strip()
        if text.endswith(("Z", "z")):
            text = text[:-1] + "+00:00"
        try:
            parsed = datetime.fromisoformat(text)
        except ValueError:
            raise ValidationError(f"{field} is not a valid ISO 8601 timestamp: {value!r}")
    elif isinstance(value, datetime):
        parsed = value
    else:
        raise ValidationError(f"{field} must be a datetime or ISO 8601 string")

    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValidationError(f"{field} must include a UTC offset (e.g. 'Z')")
    if parsed.utcoffset() != timedelta(0):
        raise ValidationError(f"{field} must be in UTC (offset +00:00)")
    return parsed.astimezone(timezone.utc)


def parse_duration_minutes(value: Any) -> int:
    """Return a positive whole number of minutes or raise ValidationError."""
    # bool is a subclass of int; True would otherwise silently mean 1 minute.
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValidationError("duration_minutes must be an integer")
    if value <= 0:
        raise ValidationError("duration_minutes must be positive")
    return value


def compute_end(start: datetime, duration_minutes: int) -> datetime:
    try:
        return start + timedelta(minutes=duration_minutes)
    except OverflowError:
        raise ValidationError("duration_minutes is too large")
