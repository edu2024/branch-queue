# Branch Queue — Tagged Service Queue for a Bank Branch

A terminal-based Python program that models a bank branch queue system.
Customers take a numbered ticket for a specific service type (`deposito`,
`retiro`, `gestion_cuenta`). Each service has its own independent FIFO queue,
so agents only call customers from their assigned service.

## Features

- **Issue ticket** — Register a customer with name and service type. Tickets
  are numbered sequentially (global counter).
- **Call next** — Dequeue the next customer for a given service type.
- **Peek next** — See who is next for a service without removing them.
- **List waiting** — Show all waiting customers, grouped by service.
- **Queue stats** — Show per-service and total waiting counts.
- **Safe input handling** — Invalid menu options and empty queues are handled
  gracefully.

## Usage

```bash
python branch_queue.py
```

```
=== Branch Queue Manager ===
1. Issue ticket
2. Call next customer
3. Peek next customer
4. List waiting customers
5. Queue stats
6. Exit
Choice:
```

## Design

The queue uses one `collections.deque` per service type (3 deques) for O(1)
issue, call-next, peek, and stats per service. See `DESIGN.md` for details.

## Requirements

Python 3.10+ — standard library only (no external packages).