# Limitations and Follow-up Risks (within scope)

| # | Limitation / risk | Impact | Suggested follow-up |
|---|---|---|---|
| 1 | Lock is in-process only | Two processes or servers would not coordinate; the invariant could be violated | With a real DB, enforce it there: transaction + `SELECT ... FOR UPDATE` on the provider row, or a PostgreSQL exclusion constraint (`EXCLUDE USING gist (provider_id WITH =, tstzrange(start,end) WITH &&) WHERE status='active'`) |
| 2 | No persistence | All bookings lost on restart | Add a repository backed by the project's real database |
| 3 | Single global lock | All providers serialise; limits throughput | Per-provider locks |
| 4 | O(n) conflict scan | Slow with many appointments | Per-provider sorted index / DB index on `(provider_id, start)` |
| 5 | Non-UTC offsets rejected | Callers in other zones must convert first; could surprise clients | Decide at the API layer whether to accept offsets and normalise |
| 6 | No idempotency key on `book` | A client retry after a timeout creates a new ID; the second attempt then conflicts with the first, which is safe but confusing | Optional client-supplied idempotency key |
| 7 | No upper bound on duration, no past-date check | A 100-year booking or a booking in the past is accepted | Add business rules when requirements exist |
| 8 | No ownership check on cancel | Anyone with an id can cancel | Needs authentication, which is out of scope |
| 9 | Cancelled rows are never purged | Memory growth | Retention policy |
| 10 | Concurrency tests use threads and a sleep to widen the race | Tests are probabilistic in principle, though they fail reliably when the lock is removed (see mutation evidence) | Add a database-level concurrency test when a DB exists |
