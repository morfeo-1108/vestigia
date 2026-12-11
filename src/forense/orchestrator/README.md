# Orquestador — por construir

Planifica el caso y reparte tareas a los agentes. Propone; no decide.

- Flujos deterministas y reanudables. Propuesta: Temporal (a confirmar por el perito).
  Las llamadas al modelo son actividades dentro del flujo, nunca el flujo mismo.
- Cada fase con puerta llama a `GateKeeper.require(...)` antes de avanzar.
- Solo usa herramientas con informe de validacion vigente (`docs/06`).
- Lee los manifiestos `agents/*/agent.yaml` para saber que puede hacer cada agente.
