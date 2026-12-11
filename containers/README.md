# Catalogo de herramientas

`tools.lock.yaml` es el catalogo canonico: toda herramienta que declare un agente debe
estar aqui (lo comprueba `tests/test_catalog.py`).

- La resolucion es cerrada (`src/forense/core/catalog.py`): una herramienta solo se
  ejecuta si tiene version, imagen por digest exacto, `validada: true` e informe.
- Con `FORENSE_MODO=desarrollo` basta version y digest: la ejecucion queda marcada como
  `herramienta-sin-validar` y ese caso no puede cerrarse como real.
- Tal como se entrega, **ninguna herramienta puede ejecutarse**, ni en desarrollo: faltan
  los digests. El primer trabajo es construir o descargar las imagenes y fijarlos.
- **No inventar digests.** Se llenan con el valor real al construir o descargar cada imagen.
- Tipos: `contenedor` (analisis), `adquisicion`, `sandbox`, `remota`, `servicio`. Solo
  `contenedor` pasa por el ejecutor de analisis.
