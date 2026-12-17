# Branch Queue — Notas de Diseño

## ¿Por qué un deque por tipo de servicio?

La cola usa un diccionario de `collections.deque` — uno por tipo de servicio
(`deposito`, `retiro`, `gestion_cuenta`). Esta estructura se eligió tras
evaluar las siguientes alternativas:

| Alternativa | Inconveniente |
|---|---|
| Lista única compartida | `call_next` debe escanear a todos los clientes en espera para encontrar al siguiente de un servicio: O(n) por llamada. |
| `deque` único + filtrar al llamar | Mismo coste de escaneo; los agentes se bloquean conceptualmente entre sí. |
| Ordenar en cada inserción | O(n log n) por ticket; innecesario para tres carriles de servicio fijos. |

Con un deque por servicio, **todas las operaciones son O(1)**:

- `issue_ticket` → `append` al deque correcto.
- `call_next` / `peek_next` → leer del frente del deque correcto.
- `stats` → `len()` de cada deque.

Los agentes trabajan completamente independientes — el agente de depósitos
llama a su siguiente cliente sin importar cuánta gente espere para retiros
o gestión de cuentas. Este es el requisito clave de la responsable de
operaciones.

## Numeración de tickets

Los tickets usan un contador secuencial global (`self._next_number`)
compartido entre todos los servicios. Esto refleja el comportamiento real
donde los clientes toman un único ticket numerado y el número no codifica
el servicio — el servicio lo determina la etiqueta del ticket, no su número.

## Escenario de mutación concurrente

Si el sistema fuera compartido por varios quioscos emitiendo tickets y
varios agentes llamando clientes simultáneamente, podrían surgir dos
problemas:

1. **Números de ticket duplicados**: Dos quioscos podrían leer el mismo
   valor del contador.
2. **Condición de carrera en `call_next`**: Dos agentes del **mismo**
   tipo de servicio podrían leer el mismo ticket del frente antes de que
   ninguno lo elimine, llamando dos veces al mismo cliente.

### Mitigación

Para el **contador**, usar un bloqueo thread-safe (`threading.Lock` al
incrementar `self._next_number`, o una secuencia atómica de base de datos
en producción).

Para **`call_next`**, serializar todas las mutaciones bajo un mismo bloqueo:

```
lock.acquire()
try:
    ticket = queue.call_next(servicio)
finally:
    lock.release()
```

- Cada `issue_ticket` y `call_next` adquiere el mismo bloqueo.
- El par `peek` + `popleft` en `call_next` debe ser atómico — leer el
  siguiente ticket y eliminarlo sin liberar el bloqueo entre medias.
- Esto garantiza que cada cliente sea llamado exactamente una vez y que
  un ticket emitido mientras un agente desencola no se pierda ni se salte.

Un bloqueo distribuido (ej. advisory lock de PostgreSQL o Redis Redlock)
sería necesario si los quioscos y terminales de agentes están en máquinas
distintas, pero el principio es el mismo.