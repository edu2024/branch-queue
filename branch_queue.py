#!/usr/bin/env python3
"""
Branch Queue — Tagged Service Queue for a Bank Branch.

A terminal-based Python program that models a branch queue where customers
take a numbered ticket for a specific service type (deposito, retiro,
gestion_cuenta). Each service has its own independent FIFO queue, and
service agents only call customers from their assigned queue.

Standard library only: collections.deque, datetime, dataclasses, itertools.
"""

from __future__ import annotations

import sys
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime
from itertools import count
from typing import NoReturn


# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------

SERVICE_TYPES = ("deposito", "retiro", "gestion_cuenta")

SERVICE_LABELS: dict[str, str] = {
    "deposito": "deposits",
    "retiro": "withdrawals",
    "gestion_cuenta": "account management",
}


@dataclass
class Ticket:
    """A numbered ticket taken by a customer."""

    ticket_number: int
    customer_name: str
    service: str  # one of SERVICE_TYPES
    issued_at: datetime = field(default_factory=datetime.now)

    def __repr__(self) -> str:
        return (
            f"#{self.ticket_number:04d} — {self.customer_name} "
            f"[{self.service}] — {self.issued_at.isoformat()}"
        )


# ---------------------------------------------------------------------------
# Custom exception
# ---------------------------------------------------------------------------

class QueueEmptyError(Exception):
    """Raised when trying to dequeue/peek from an empty service queue."""


# ---------------------------------------------------------------------------
# Branch Queue — core data structure
# ---------------------------------------------------------------------------

class BranchQueue:
    """A multi-service queue for a bank branch.

    Internally uses one ``collections.deque`` per service type.  Tickets are
    numbered sequentially with a global counter shared across all services.

    This design gives O(1) issue, call-next, peek, and stats per service.
    """

    def __init__(self) -> None:
        self._queues: dict[str, deque[Ticket]] = {
            svc: deque() for svc in SERVICE_TYPES
        }
        self._counter = count(1)

    # -- public operations --------------------------------------------------

    def issue_ticket(self, customer_name: str, service: str) -> Ticket:
        """Issue a new ticket and add the customer to the correct queue.

        Returns the newly created ``Ticket``.
        """
        ticket = Ticket(
            ticket_number=next(self._counter),
            customer_name=customer_name,
            service=service,
        )
        self._queues[service].append(ticket)
        return ticket

    def call_next(self, service: str) -> Ticket:
        """Dequeue and return the next customer waiting for *service*.

        Raises ``QueueEmptyError`` if that service queue is empty.
        """
        q = self._queues[service]
        if not q:
            raise QueueEmptyError(
                f"No customers waiting for '{service}'."
            )
        return q.popleft()

    def peek_next(self, service: str) -> Ticket:
        """Return the next customer for *service* without removing them.

        Raises ``QueueEmptyError`` if that service queue is empty.
        """
        q = self._queues[service]
        if not q:
            raise QueueEmptyError(
                f"No customers waiting for '{service}'."
            )
        return q[0]

    def list_waiting(self) -> dict[str, list[Ticket]]:
        """Return all waiting customers grouped by service type, in FIFO order."""
        return {svc: list(self._queues[svc]) for svc in SERVICE_TYPES}

    def stats(self) -> dict:
        """Return per-service counts and a total.

        Example::

            {'deposito': 3, 'retiro': 0, 'gestion_cuenta': 2, 'total': 5}
        """
        per_service = {svc: len(self._queues[svc]) for svc in SERVICE_TYPES}
        return {**per_service, "total": sum(per_service.values())}

    def __len__(self) -> int:
        return sum(len(q) for q in self._queues.values())


# ---------------------------------------------------------------------------
# CLI helpers
# ---------------------------------------------------------------------------

def _input_int(prompt: str, *, min_val: int | None = None,
               max_val: int | None = None) -> int:
    """Loop until the user enters a valid integer (optionally in [min, max])."""
    while True:
        raw = input(prompt).strip()
        if not raw:
            continue
        try:
            value = int(raw)
        except ValueError:
            print("Invalid input. Please enter a number.")
            continue
        if min_val is not None and value < min_val:
            print(f"Value must be >= {min_val}.")
            continue
        if max_val is not None and value > max_val:
            print(f"Value must be <= {max_val}.")
            continue
        return value


def _input_nonempty_string(prompt: str) -> str:
    """Loop until the user enters a non-empty string."""
    while True:
        raw = input(prompt).strip()
        if raw:
            return raw
        print("Name cannot be empty.")


def _choose_service(prompt: str) -> str:
    """Loop until the user enters a valid service key."""
    while True:
        raw = input(prompt).strip().lower()
        if raw in SERVICE_TYPES:
            return raw
        print(
            f"Invalid service. Choose from: "
            f"{', '.join(SERVICE_TYPES)}."
        )


# ---------------------------------------------------------------------------
# CLI Menu
# ---------------------------------------------------------------------------

MENU = """\
=== Branch Queue Manager ===
1. Issue ticket
2. Call next customer
3. Peek next customer
4. List waiting customers
5. Queue stats
6. Exit
Choice: """


def main() -> NoReturn:
    queue = BranchQueue()

    while True:
        choice = _input_int(MENU, min_val=1, max_val=6)

        # ---- 1. Issue ticket ----------------------------------------------
        if choice == 1:
            name = _input_nonempty_string("Customer name: ")
            svc = _choose_service(
                "Service type (deposito, retiro, gestion_cuenta): "
            )
            ticket = queue.issue_ticket(name, svc)
            print(
                f"Ticket #{ticket.ticket_number:04d} issued — "
                f"{name} ({svc})\n"
            )

        # ---- 2. Call next customer ----------------------------------------
        elif choice == 2:
            svc = _choose_service("Service to call next for: ")
            try:
                ticket = queue.call_next(svc)
            except QueueEmptyError as exc:
                print(f"{exc}\n")
            else:
                print(
                    f"Calling: #{ticket.ticket_number:04d} "
                    f"{ticket.customer_name} ({svc})\n"
                )

        # ---- 3. Peek next customer ----------------------------------------
        elif choice == 3:
            svc = _choose_service("Service to peek for: ")
            try:
                ticket = queue.peek_next(svc)
            except QueueEmptyError as exc:
                print(f"{exc}\n")
            else:
                print(
                    f"Next for '{svc}': #{ticket.ticket_number:04d} "
                    f"{ticket.customer_name}\n"
                )

        # ---- 4. List waiting customers ------------------------------------
        elif choice == 4:
            grouped = queue.list_waiting()
            any_waiting = any(v for v in grouped.values())
            if not any_waiting:
                print("No customers waiting.\n")
            else:
                print("Waiting customers (by service):")
                for svc in SERVICE_TYPES:
                    tickets = grouped[svc]
                    label = SERVICE_LABELS.get(svc, svc)
                    if not tickets:
                        print(f"  [{label}] — empty")
                    else:
                        print(f"  [{label}]:")
                        for t in tickets:
                            print(f"    #{t.ticket_number:04d} — {t.customer_name}")
                print()

        # ---- 5. Queue stats -----------------------------------------------
        elif choice == 5:
            s = queue.stats()
            print(f"Queue stats:")
            for svc in SERVICE_TYPES:
                label = SERVICE_LABELS.get(svc, svc)
                print(f"  {label}: {s[svc]}")
            print(f"  Total: {s['total']}\n")

        # ---- 6. Exit ------------------------------------------------------
        elif choice == 6:
            print("Goodbye!")
            sys.exit(0)


if __name__ == "__main__":
    main()