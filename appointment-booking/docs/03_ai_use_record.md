# AI Prompt and Use Record

> **Candidate note:** Items marked **[CONFIRM]** are decisions only you can make. Read each
> AI suggestion, change the decision to Accepted / Edited / Rejected as honestly as it
> reflects what *you* did, and add anything you changed. Do not submit this record with
> the [CONFIRM] markers still in place. No credentials or personal data appear in the
> prompts below.

**AI tool used:** Claude (Anthropic), chat interface.
**Activities:** task decomposition, implementation, test design, documentation draft.

## 1. Prompts used

| # | Prompt (verbatim or summarised) | Purpose |
|---|---|---|
| P1 | "please help me to write a python code for below scenario. Please give separate file and name or please provide a complete folder so that I can download and import in VS Code, please provide order wise" + the assessment brief (Appointment Booking, acceptance criteria 1–7) | Generate the project |

## 2. AI response summary and decisions

| # | AI suggestion | Files / decisions informed | Decision |
|---|---|---|---|
| S1 | Use the in-memory fallback, since no starter was supplied | whole project | **[CONFIRM]** |
| S2 | Half-open intervals `[start, end)`; overlap = `a.start < b.end and b.start < a.end` | `models.py`, invariant in spec | **[CONFIRM]** |
| S3 | Atomic check-and-insert under one `threading.Lock` inside the store | `store.py`, spec §6 | **[CONFIRM]** |
| S4 | Soft-cancel (keep cancelled rows) so double-cancel returns `already_cancelled` | `store.py`, `service.py` | **[CONFIRM]** |
| S5 | Reject naive timestamps and non-UTC offsets rather than converting | `validation.py`, assumptions #1 | **[CONFIRM]** |
| S6 | Reject `bool` as a duration (`True` is an `int` in Python) | `validation.py`, tests | **[CONFIRM]** |
| S7 | `book` raises on error; `cancel` returns a result object | `service.py`, spec §4 | **[CONFIRM]** |
| S8 | Overridable `_find_conflict` hook + `SlowCheckStore` in tests to make the race reproducible | `tests/test_concurrency.py` | **[CONFIRM]** |
| S9 | Catch `OverflowError` from huge durations and report `ValidationError` | `validation.py`, test case `minutes=10**12` | **[CONFIRM]** |

## 3. Independent verification evidence

Commands run from the project root with Python 3.13 and pytest 9.1:

```
python -m pytest -v        ->  41 passed in 0.58s
python -m appointment_booking   ->  demo output matches expected behaviour
```

**Mutation checks** (deliberately broken copies of the code, to show the tests can fail):

| Injected bug | Result | Tests that caught it |
|---|---|---|
| Lock replaced by a no-op | 2 failed, 39 passed | `test_same_slot_exactly_one_winner`, `test_concurrent_overlapping_requests_never_leave_overlaps` |
| Closed-interval overlap (`<=`) | 2 failed, 39 passed | `test_adjacent_after_allowed`, `test_adjacent_before_allowed` |
| Cancelled appointments still block | 2 failed, 39 passed | `test_cancel_frees_the_slot`, `test_double_cancel_does_not_cancel_the_replacement` |

**Manual review checklist [CONFIRM — tick what you actually did]:**
- [ ] Read every source file and can explain the overlap condition and why the lock covers both check and insert
- [ ] Ran the test suite myself
- [ ] Ran the demo and compared its output to the acceptance criteria
- [ ] Tried at least one extra case of my own: ______________________
- [ ] Changes I made to AI output: ______________________
- [ ] Suggestions I rejected and why: ______________________

## 4. Acceptance criteria traceability

| Criterion | Where covered |
|---|---|
| 1 Valid booking | `test_successful_booking`, `test_accepts_aware_utc_datetime` |
| 2 Overlap rejected; providers independent | `test_same_provider_overlap_rejected`, `test_different_providers_do_not_conflict` |
| 3 Adjacency allowed | `test_adjacent_after_allowed`, `test_adjacent_before_allowed` |
| 4 Cancel frees slot; clear missing/double result | `test_cancel_frees_the_slot`, `test_cancel_unknown_id`, `test_cancel_twice` |
| 5 Invalid input, no state change | `test_invalid_input_rejected_without_side_effects`, `test_cancel_with_missing_identifier_rejected` |
| 6 Tests incl. concurrency | `tests/test_booking.py`, `tests/test_concurrency.py` |
| 7 AI record | this file |
