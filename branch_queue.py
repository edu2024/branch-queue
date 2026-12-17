#!/usr/bin/env python3
"""
Branch Queue — Gestor de Cola por Servicio para una Sucursal Bancaria.

Un programa Python para terminal que modela un sistema de colas donde los
clientes toman un ticket numerado para un tipo de servicio específico
(deposito, retiro, gestion_cuenta). Cada servicio tiene su propia cola FIFO
independiente, y los agentes solo llaman clientes de su cola asignada.

Solo biblioteca estándar: collections.deque, datetime, dataclasses.
"""

from __future__ import annotations

import sys
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime
from typing import NoReturn


# ---------------------------------------------------------------------------
# Modelo de datos
# ---------------------------------------------------------------------------

SERVICE_TYPES = ("deposito", "retiro", "gestion_cuenta")


@dataclass
class Ticket:
    """Un ticket numerado tomado por un cliente."""

    number: int       # contador secuencial global
    client_name: str
    service_type: str  # uno de SERVICE_TYPES
    issued_at: datetime = field(default_factory=datetime.now)

    def __repr__(self) -> str:
        return (
            f"#{self.number:04d} — {self.client_name} "
            f"[{self.service_type}]"
        )


# ---------------------------------------------------------------------------
# Excepción personalizada
# ---------------------------------------------------------------------------

class QueueEmptyError(Exception):
    """Se lanza al intentar desencolar/peek de una cola vacía."""


# ---------------------------------------------------------------------------
# Branch Queue — estructura de datos principal
# ---------------------------------------------------------------------------

class BranchQueue:
    """Cola multi-servicio para una sucursal bancaria.

    Internamente usa un ``collections.deque`` por tipo de servicio.
    Los tickets se numeran secuencialmente con un contador global
    compartido entre todos los servicios.

    Este diseño ofrece O(1) en emisión, llamada, peek y stats por servicio.
    """

    def __init__(self) -> None:
        self._queues: dict[str, deque[Ticket]] = {
            svc: deque() for svc in SERVICE_TYPES
        }
        self._next_number = 1

    # -- Operaciones públicas -----------------------------------------------

    def issue_ticket(self, client_name: str, service_type: str) -> Ticket:
        """Emitir un nuevo ticket y agregar al cliente a la cola correcta.

        Devuelve el ``Ticket`` recién creado.
        """
        ticket = Ticket(
            number=self._next_number,
            client_name=client_name,
            service_type=service_type,
        )
        self._next_number += 1
        self._queues[service_type].append(ticket)
        return ticket

    def call_next(self, service_type: str) -> Ticket:
        """Desencolar y devolver el siguiente cliente para *service_type*.

        Lanza ``QueueEmptyError`` si esa cola de servicio está vacía.
        """
        q = self._queues[service_type]
        if not q:
            raise QueueEmptyError(
                f"No hay clientes esperando para {service_type}."
            )
        return q.popleft()

    def peek_next(self, service_type: str) -> Ticket:
        """Devolver el siguiente cliente para *service_type* sin retirarlo.

        Lanza ``QueueEmptyError`` si esa cola de servicio está vacía.
        """
        q = self._queues[service_type]
        if not q:
            raise QueueEmptyError(
                f"No hay clientes esperando para {service_type}."
            )
        return q[0]

    def list_waiting(self) -> dict[str, list[Ticket]]:
        """Devolver todos los clientes en espera agrupados por servicio, en orden FIFO."""
        return {svc: list(self._queues[svc]) for svc in SERVICE_TYPES}

    def stats(self) -> dict:
        """Devolver conteos por servicio y un total.

        Ejemplo::

            {'deposito': 3, 'retiro': 0, 'gestion_cuenta': 2, 'total': 5}
        """
        per_service = {svc: len(self._queues[svc]) for svc in SERVICE_TYPES}
        return {**per_service, "total": sum(per_service.values())}

    def __len__(self) -> int:
        return sum(len(q) for q in self._queues.values())


# ---------------------------------------------------------------------------
# Helpers de CLI
# ---------------------------------------------------------------------------

def _input_int(prompt: str, *, min_val: int | None = None,
               max_val: int | None = None) -> int:
    """Bucle hasta que el usuario ingrese un entero válido (opcionalmente en [min, max])."""
    while True:
        raw = input(prompt).strip()
        if not raw:
            continue
        try:
            value = int(raw)
        except ValueError:
            print("Entrada inválida. Por favor ingresa un número.")
            continue
        if min_val is not None and value < min_val:
            print(f"El valor debe ser >= {min_val}.")
            continue
        if max_val is not None and value > max_val:
            print(f"El valor debe ser <= {max_val}.")
            continue
        return value


def _input_nonempty_string(prompt: str) -> str:
    """Bucle hasta que el usuario ingrese un texto no vacío."""
    while True:
        raw = input(prompt).strip()
        if raw:
            return raw
        print("El nombre no puede estar vacío.")


def _choose_service(prompt: str) -> str:
    """Bucle hasta que el usuario ingrese un servicio válido."""
    while True:
        raw = input(prompt).strip().lower()
        if raw in SERVICE_TYPES:
            return raw
        print(
            f"Servicio inválido. Elige entre: "
            f"{', '.join(SERVICE_TYPES)}."
        )


# ---------------------------------------------------------------------------
# Menú CLI
# ---------------------------------------------------------------------------

MENU = """\
=== Branch Queue Manager ===
1. Issue ticket
2. Call next client
3. View waiting list
4. Queue stats
5. Exit
Choice: """


def main() -> NoReturn:
    queue = BranchQueue()

    while True:
        choice = _input_int(MENU, min_val=1, max_val=5)

        # ---- 1. Issue ticket ----------------------------------------------
        if choice == 1:
            name = _input_nonempty_string("Client name: ")
            svc = _choose_service(
                "Service (deposito / retiro / gestion_cuenta): "
            )
            ticket = queue.issue_ticket(name, svc)
            print(
                f"Ticket #{ticket.number} issued for "
                f"{name} ({svc}).\n"
            )

        # ---- 2. Call next client ------------------------------------------
        elif choice == 2:
            svc = _choose_service("Service to call: ")
            try:
                ticket = queue.call_next(svc)
            except QueueEmptyError as exc:
                print(f"{exc}\n")
            else:
                print(
                    f"Calling ticket #{ticket.number} — "
                    f"{ticket.client_name} ({svc})\n"
                )

        # ---- 3. View waiting list -----------------------------------------
        elif choice == 3:
            grouped = queue.list_waiting()
            any_waiting = any(v for v in grouped.values())
            if not any_waiting:
                print("No clients waiting.\n")
            else:
                print("Waiting by service:")
                for svc in SERVICE_TYPES:
                    tickets = grouped[svc]
                    display = [
                        f"#{t.number} {t.client_name}" for t in tickets
                    ]
                    print(f"  {svc}: [{', '.join(display)}]")
                print()

        # ---- 4. Queue stats -----------------------------------------------
        elif choice == 4:
            s = queue.stats()
            print(f"Queue stats: {s}\n")

        # ---- 5. Exit ------------------------------------------------------
        elif choice == 5:
            print("Goodbye!")
            sys.exit(0)


if __name__ == "__main__":
    main()