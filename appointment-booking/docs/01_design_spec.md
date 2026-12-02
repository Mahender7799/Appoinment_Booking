# Design Specification: Conflict-Safe Appointment Booking

## 1. Scope
Booking and cancellation of provider appointments, with the guarantee that a provider
never has two overlapping **active** appointments. No starter project was supplied, so
this is the minimal in-memory service fallback. No frontend, auth, notifications,
recurring availability, calendar integration, deployment, or database.

## 2. Service boundary
```
caller ──> BookingService ──> InMemoryAppointmentStore
           (validate, build,     (owns data + the lock;
            map results)          atomic check-and-insert)
```
| Module | Responsibility |
|---|---|
| `errors.py` | `ValidationError`, `ConflictError` |
| `models.py` | `Appointment` (frozen dataclass), status/outcome enums, `CancelResult` |
| `validation.py` | Pure input checks: ids, UTC timestamps, duration |
| `store.py` | In-memory storage; atomic `add_if_free`, `cancel` |
| `service.py` | Public API: `book`, `cancel`, `get`, `list_active_for_provider` |

## 3. Data design
`Appointment(id, provider_id, customer_id, start, end, status)`
- `id`: server-generated UUID4.
- `start`/`end`: timezone-aware UTC datetimes. `end = start + duration_minutes`.
- `status`: `active` | `cancelled`. Cancelled rows are **kept** (soft cancel) so a repeat
  cancel can return `already_cancelled` instead of `not_found`.

## 4. API
| Call | Success | Failure |
|---|---|---|
| `book(provider_id, customer_id, start, duration_minutes)` | returns `Appointment` | `ValidationError` (bad input), `ConflictError` (overlap, includes the conflicting id) |
| `cancel(appointment_id)` | `CancelResult(outcome=CANCELLED)` | `NOT_FOUND` / `ALREADY_CANCELLED` returned as results (not exceptions); `ValidationError` only for a blank id |

Rationale for the split: a double-cancel is a normal, retry-safe situation, so it is a
result. A rejected booking is an error the caller must handle, so it is an exception.

## 5. Booking invariant
> For any provider, no two appointments with `status = active` have intersecting
> half-open intervals `[start, end)`.

Overlap test: `a.start < b.end and b.start < a.end`. Equal endpoints do not intersect,
which gives the required "adjacent is allowed" behaviour. Different providers are
never compared. Cancelled appointments are ignored by the check.

## 6. Concurrency approach
The check and the insert must be one atomic step, otherwise two threads can both pass
the check and both insert (check-then-act race). `InMemoryAppointmentStore.add_if_free`
holds a single `threading.Lock` across both steps. `cancel` takes the same lock, so a
concurrent cancel/book pair is serialised and "exactly one cancel wins" holds.

Validation runs *before* the lock and before any store access, so invalid input cannot
change stored data.

## 7. Key trade-offs
- **One global lock** instead of per-provider locks: simplest correct option. Throughput
  is not a goal for this slice. Per-provider locking is a straightforward later change.
- **Linear scan** for conflicts: O(n) in total appointments. Fine for a prototype;
  a per-provider sorted index would give O(log n).
- **Process-local lock**: correct for threads in one process only (see limitations).
- **Soft cancel**: uses a little more memory, buys clear cancel results.

## 8. Testing strategy
`tests/test_booking.py`: success, overlap (5 shapes), adjacency both sides, 1-minute
overlap, different providers, cancel/rebook, missing/double cancel, stale-id cancel,
18 invalid-input cases checked for no side effects.
`tests/test_concurrency.py`: 20 threads racing for one slot (exactly one wins); mixed
overlapping slots (no overlaps survive); different providers in parallel; concurrent
cancel. The store subclass `SlowCheckStore` sleeps inside the check to make the race
reproducible; see the mutation evidence in `03_ai_use_record.md`.
