# Agentes

Un directorio por agente con su manifiesto `agent.yaml`: modulos CHFI que cubre, tareas,
herramientas y reglas. Son 23. Mapa completo en `docs/09-mapa-chfi.md`.

Todos comparten tres reglas: ejecutan solo a traves de un ejecutor del nucleo, enlazan
cada hallazgo a su salida de origen y nunca emiten conclusiones.
