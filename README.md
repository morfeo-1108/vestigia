# Vestigia — ecosistema forense asistido por agentes

**Qué es:** ecosistema forense asistido por agentes. Un orquestador coordina agentes que ejecutan herramientas forenses validadas sobre evidencia en solo lectura, con bitácora encadenada por hash y cinco puertas de aprobación. La IA no genera hallazgos; el perito es la única autoridad.


> El perito decide.

Un orquestador coordina agentes especializados que ejecutan herramientas forenses
validadas sobre copias de solo lectura. El perito aprueba cada paso critico (puertas
A1-A5) y firma el dictamen. La IA nunca es la fuente de un hallazgo.

## Estado

**Prototipo de arquitectura (v0.3.0). No apto para evidencia real.**

- **Con codigo y pruebas:** dominio estricto, bitacora encadenada, aprobaciones,
  ejecutor de analisis (probado con procesos simulados, no con Podman), catalogo cerrado
  con modo desarrollo, control de cierre, verificacion determinista y triage.
- **Especificado, sin codigo:** PostgreSQL, boveda, custodia, adquisicion, adquisicion
  remota, hallazgos, orquestador, consola, los 23 agentes y el arnes de validacion.
- **Al final:** WebAuthn, firma digital, sello de tiempo y revision juridica.
- **Limites que ningun software elimina:** `docs/11-limites-y-mitigaciones.md`.

El prompt para Claude Code esta en `PROMPT.md`.

## Empezar

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install --require-hashes -r requirements/dev.lock
pip install --no-deps -e .
pytest
export FORENSE_MODO=desarrollo   # para recorrer el flujo sin WebAuthn
```

Luego abre el proyecto con Claude Code: leera `CLAUDE.md` y seguira `docs/08-orden-construccion.md`.

## Mapa

| Ruta | Contenido |
| --- | --- |
| `CLAUDE.md` | Reglas de trabajo para Claude Code |
| `docs/` | Especificaciones 00 a 14: principios, arquitectura, custodia, amenazas, ejecutores, flujo, orden, limites, verificacion, triage, expansiones |
| `PROMPT.md` | Prompt para Claude Code |
| `src/forense/domain/` | Modelos, errores y canonicalizacion |
| `src/forense/core/` | Bitacora, aprobaciones, catalogo, verificacion, triage, cierre, ejecutores |
| `src/forense/orchestrator/` | Orquestador (flujos deterministas) |
| `src/forense/agents/` | 23 agentes, cada uno con su manifiesto `agent.yaml` |
| `src/forense/console/` | Consola del perito |
| `db/migrations/` | Esquema append-only de la bitacora |
| `containers/` | Catalogo canonico de herramientas (`tools.lock.yaml`) |
| `requirements/` | Locks de dependencias con hashes |
| `validation/` | Arnes de validacion contra imagenes de referencia |
| `casos/` | Datos de casos (ignorado por git) |
