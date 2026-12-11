# Remediacion de la auditoria del 11 de noviembre de 2026

Auditoria sobre la version 0.1.0 (21 hallazgos: 3 altos, 14 medios, 4 bajos).
Esta version (0.2.0) responde asi. **"Corregido" significa corregido en el codigo y
cubierto por pruebas de este repositorio; no equivale a validado en un entorno real.**

El criterio de salida de la auditoria sigue vigente: este sistema **no es apto para
evidencia real**.

| ID | Hallazgo | Estado | Que se hizo | Que falta |
| --- | --- | --- | --- | --- |
| H-01 | Symlink en `/out` sobrescribe archivos del host | Corregido (proceso simulado) | El host ya no escribe en `out/`; logs en `logs/` con creacion exclusiva y sin seguir enlaces; la recoleccion rechaza enlaces y archivos especiales | Probar con Podman real |
| H-02 | No se re-hashea la evidencia | Corregido (proceso simulado) | Hash antes y despues, tambien si la herramienta falla; fallo cerrado; ambos valores en `ToolRun` | Snapshots inmutables / boveda; registro en bitacora; Podman real |
| H-03 | Identidad del aprobador autodeclarada | **Aplazado por decision del perito** | `approve()` deriva la identidad de un `IdentityVerifier`. Para no frenar las pruebas existe `DevIdentityVerifier`: solo arranca con `FORENSE_MODO=desarrollo`, marca cada aprobacion como `desarrollo-sin-verificar` y esos casos no pueden cerrarse como reales | WebAuthn: lo ultimo en implementarse, obligatorio antes de evidencia real |
| M-01 | Digest validado por subcadena | Corregido | `parse_image_ref` unico: digest de 64 hex exacto, sin tag ni sufijos | — |
| M-02 | `chunk_size=0` da hash vacio | Corregido | Se rechaza fuera de 1..64 MiB | — |
| M-03 | Aprobaciones incoherentes | Corregido | Validador de coherencia en el modelo | — |
| M-04 | A4 sin sujeto; aprobacion no ligada a version | Corregido | `subject_id` obligatorio en A4; `subject_digest` obligatorio en toda decision | Definir el digest canonico de plan, hallazgo y dictamen al construirlos |
| M-05 | Candado por instancia | Corregido (en memoria) | Atomicidad movida al repositorio (`append_atomic`) | Repositorio PostgreSQL y pruebas multiproceso |
| M-06 | Aprobacion sin verificar la cadena | Corregido | Toda decision lee con `verified_events()` | — |
| M-07 | Migracion no valida inserciones | **Parcial, sin probar** | Restricciones de formato, coherencia payload/columnas y trigger de enlace con bloqueo por caso | Ejecutar y probar en PostgreSQL real; roles efectivos |
| M-08 | Salidas y recursos sin cotas | Corregido en parte | Logs a disco con limite y corte; limite total de salidas; memoria, CPU y PIDs en el comando | Cuota de disco durante la ejecucion; probar limites en runtime real |
| M-09 | Catalogo incompleto | Corregido (estructura) | Catalogo canonico con las 61 herramientas; resolucion cerrada; prueba de que los manifiestos solo usan herramientas catalogadas | Versiones, digests e informes reales: hoy **ninguna herramienta puede ejecutarse**, ni en desarrollo, porque faltan los digests |
| M-10 | Tareas remotas sin flujo controlado | Especificado | Etapa de adquisicion remota en `docs/05`; marca en manifiestos; accion `ADQUISICION_REMOTA` | Implementarla |
| M-11 | El wheel omite los manifiestos | Corregido | `package-data`; verificado instalando el wheel en un entorno limpio (15 manifiestos) | — |
| M-12 | Dependencias sin lock | Corregido | `requirements/*.lock` con hashes, probado con `--require-hashes` | Fijar tambien el backend de build; revisar los locks antes de adoptarlos |
| M-13 | `run()` sin pruebas | Parcial | Pruebas con proceso simulado y con procesos reales sin contenedor | Integracion con Podman e imagen inocua por digest |
| M-14 | Arnes de validacion ausente | Pendiente | El bloqueo por defecto ya existe (M-09); en desarrollo se permite ejecutar sin validar, con marca que impide el cierre real | Construir el arnes e informes |
| L-01 | Sin modo estricto | Corregido | `strict=True` en todos los modelos de dominio | — |
| L-02 | Canonicalizacion admite claves no textuales | Corregido | Solo JSON puro; se rechazan claves no textuales y flotantes | — |
| L-03 | `ToolRun` con tiempos ambiguos | Corregido | Zona horaria obligatoria, UTC, fin ≥ inicio | — |
| L-04 | Amenazas sin estado | Corregido | `docs/03` marca el estado de cada control | Mantenerlo al dia |

## Brechas estructurales (seccion 5 de la auditoria)

Siguen abiertas: flujo de extremo a extremo, persistencia probatoria, identidad pericial
fuerte y sello externo, validacion operativa de herramientas, modelo de amenazas
ampliado y encaje legal colombiano. Se anadio un flujo de CI (`.github/workflows/ci.yml`)
que **no se ha ejecutado en GitHub**.
