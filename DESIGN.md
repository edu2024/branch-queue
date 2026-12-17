# Branch Queue — Design Notes

## Why one deque per service type?

The queue uses a dictionary of `collections.deque` instances — one per service
type (`deposito`, `retiro`, `gestion_cuenta`). This design was chosen over the
alternatives for the following reasons:

| Alternative | Drawback |
|---|---|
| Single sorted list of all customers | Calling the next customer for a specific service requires scanning the entire list — O(n) per call, getting slower as the branch fills up. |
| Single `deque` + filter on call | Same problem: you must iterate until you find a matching service. |
| `heapq` with service as priority | All services would be mixed; an agent couldn't skip other services without O(log n) extra logic. |

With one deque per service, **every operation is O(1)**:

- `issue_ticket` → append to the correct deque.
- `call_next` / `peek_next` → read from the front of the correct deque.
- `stats` → read `len()` of each deque.

Agents work completely independently — a deposit agent calling their next
customer is unaffected by how many people are waiting for withdrawals or
account management. This is the key requirement from the operations manager.

## Ticket numbering

Tickets use a global sequential counter (`itertools.count(1)`) shared across
all services. This matches the real-world behaviour where customers take a
single numbered ticket and the number encodes nothing about the service —
the service is determined by the ticket's label, not its number.

## Concurrent mutation scenario

If the system were shared by multiple kiosks issuing tickets and multiple
agents calling customers simultaneously, two problems could arise:

1. **Duplicate ticket numbers**: Two kiosks could read the same counter value.
2. **Race condition on dequeue**: An agent could call the same customer twice,
   or dequeue could interleave with a new ticket being issued to the same
   deque.

### Mitigation

For the **counter**, use a thread-safe increment (`threading.Lock` around
`next(self._counter)`, or an atomic database sequence in production).

For **dequeue**, serialise all mutations under a single lock:

```
lock.acquire()
try:
    ticket = queue.call_next(service)
finally:
    lock.release()
```

This guarantees that:
- Each customer is called exactly once.
- A ticket issued while an agent is dequeuing from the same service queue
  won't be lost or skipped.

A distributed lock (e.g., PostgreSQL advisory lock or Redis Redlock) would be
needed if kiosks and agent terminals run on different machines, but the same
principle applies.