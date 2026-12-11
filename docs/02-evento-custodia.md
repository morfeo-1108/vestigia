# Especificacion del evento de custodia

Es la pieza mas critica del sistema. Implementada en `src/forense/domain/models.py`
y `src/forense/core/ledger.py`.

## Reglas

1. **Una cadena por caso**, con numero de secuencia `seq` que empieza en 1 y no tiene huecos.
2. **Todos los campos entran al hash** salvo `event_hash`. Si un campo existe, esta protegido.
3. **Canonicalizacion:** JSON puro con claves de texto ordenadas, sin espacios, sin
   flotantes, UTF-8 (`domain/canonical.py`). Nunca concatenar cadenas.
4. `event_hash = SHA-256(json_canonico(evento sin event_hash))`.
5. `prev_hash` del primer evento = 64 ceros. Los demas = `event_hash` del anterior.
6. **El llamador nunca aporta `seq`, `prev_hash` ni `event_hash`.** Entrega un borrador
   (`CustodyEventDraft`) y el repositorio los fija de forma atomica.
7. **Atomicidad en el repositorio**, no en el objeto `Ledger`: `append_atomic` lee la
   cabeza y escribe como una sola operacion, aunque varias instancias compartan el
   repositorio. En PostgreSQL: transaccion con bloqueo por caso (por construir).
8. **Solo anadir:** UPDATE, DELETE y TRUNCATE bloqueados (`db/migrations/001_ledger.sql`).
9. **Hora:** UTC obligatoria. Registrar la fuente de tiempo (`time_source`).
10. **Leer siempre verificando:** toda decision usa `Ledger.verified_events()`, que
    recorre la cadena completa y falla cerrado si esta rota.
11. **Coherencia semantica:** el modelo rechaza eventos incoherentes (ver abajo).

## Campos

| Campo | Descripcion |
| --- | --- |
| `case_id` | Caso |
| `seq`, `prev_hash`, `event_hash` | Encadenamiento (los fija el repositorio) |
| `timestamp`, `time_source` | Hora UTC y su fuente |
| `action` | Tipo de evento (enum `CustodyAction`) |
| `actor_type`, `actor_id` | Perito, agente o sistema, y cual |
| `evidence_id` | Evidencia afectada (opcional en eventos de caso) |
| `approved_by`, `gate` | Quien decide y en que puerta |
| `subject_id`, `subject_digest` | Objeto decidido y SHA-256 de su version exacta |
| `auth_method`, `auth_assertion_sha256` | Como se verifico la identidad y hash de la asercion |
| `tool` | Ejecucion: nombre, version, imagen por digest, argv, hashes de evidencia antes y despues, salidas, logs, codigo de salida |
| `location`, `reason`, `notes` | Donde, por que, observaciones |

## Coherencia de las decisiones (APROBACION / RECHAZO)

- `actor_type` debe ser `PERITO` y `approved_by` debe ser igual a `actor_id`.
- Son obligatorios `gate`, `subject_digest`, `auth_method` y `auth_assertion_sha256`.
- En A4, `subject_id` es obligatorio: se decide hallazgo por hallazgo.
- Esos campos estan prohibidos en cualquier otro tipo de evento.
- Una aprobacion vale solo para el `subject_digest` exacto: si el plan, el hallazgo o el
  dictamen cambian, hay que aprobar de nuevo. Un rechazo posterior anula la aprobacion.

## Pendiente de validar con el perito

Los campos deben poder llenar los formatos de cadena de custodia usados en Colombia
(Manual del Sistema de Cadena de Custodia de la Fiscalia y sus formatos de rotulo y
registro). **No se han verificado aqui campo por campo.** Antes de cerrar esta
especificacion, comparar contra los formatos vigentes y anadir lo que falte (por ejemplo:
numero de noticia criminal, despacho, identificacion de quien entrega y quien recibe,
descripcion del embalaje y sellos).
