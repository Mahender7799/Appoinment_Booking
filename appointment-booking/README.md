# Appointment Booking (conflict-safe, UTC, in-memory)

Prevents a provider from having overlapping active appointments. Includes booking,
cancellation, tests, and the assessment documents.

## Setup (VS Code)
1. Unzip, then **File > Open Folder...** and select `appointment-booking`.
2. Open a terminal (**Terminal > New Terminal**) and run:

```bash
python -m venv .venv
# Windows:        .venv\Scripts\activate
# macOS / Linux:  source .venv/bin/activate
pip install -r requirements.txt
```
3. In VS Code, **Ctrl+Shift+P > Python: Select Interpreter** and pick the `.venv` one.

## Run the tests
```bash
python -m pytest -v
```
Expected: `41 passed`.

## Run the demo
```bash
python -m appointment_booking
```

## Use it in code
```python
from appointment_booking import BookingService, ConflictError

svc = BookingService()
appt = svc.book("dr-a", "cust-1", "2026-12-07T09:00:00Z", 30)   # 09:00-09:30 UTC
svc.book("dr-a", "cust-2", "2026-12-07T09:30:00Z", 30)          # adjacent: OK
try:
    svc.book("dr-a", "cust-3", "2026-12-07T09:15:00Z", 30)      # overlap
except ConflictError as e:
    print(e)
print(svc.cancel(appt.id).outcome)                              # CancelOutcome.CANCELLED
```

## Reading order
| Order | File | What it is |
|---|---|---|
| 1 | `appointment_booking/errors.py` | Exceptions |
| 2 | `appointment_booking/models.py` | `Appointment`, enums, overlap rule |
| 3 | `appointment_booking/validation.py` | Input checks (UTC, duration, ids) |
| 4 | `appointment_booking/store.py` | In-memory store + lock |
| 5 | `appointment_booking/service.py` | Public `BookingService` |
| 6 | `appointment_booking/__main__.py` | Demo script |
| 7 | `tests/test_booking.py` | Functional tests |
| 8 | `tests/test_concurrency.py` | Race-condition tests |
| 9 | `docs/01_design_spec.md` | Design specification |
| 10 | `docs/02_assumptions_and_invariant.md` | Assumptions note |
| 11 | `docs/03_ai_use_record.md` | AI prompt/use record (**complete the [CONFIRM] items**) |
| 12 | `docs/04_limitations.md` | Limitations and follow-ups |

Python 3.9+ required (developed on 3.13).
