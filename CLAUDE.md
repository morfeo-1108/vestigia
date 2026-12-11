# CLAUDE.md — reglas de trabajo

Este repositorio es un ecosistema forense digital. Su salida final son dictamenes
periciales que deben resistir un contrainterrogatorio. Lee `docs/` antes de escribir codigo.

## Estado

Prototipo de arquitectura, **no apto para evidencia real**. Fue auditado; el estado de cada
hallazgo esta en `docs/10-auditoria-remediacion.md`. Sigue el orden de
`docs/08-orden-construccion.md`: primero el flujo completo en modo desarrollo. No declares "corregido" nada que no tenga una prueba que
lo demuestre, y distingue siempre entre probado con simulacion y probado en entorno real.

## Forma de trabajar

- **No se construye un MVP.** Se construye el arbol completo del ecosistema, de la raiz
  a las hojas, en el orden de `docs/08-orden-construccion.md`. No recortes alcance; si
  algo no se puede hacer aun, dejalo especificado y marcado, no eliminado.
- Trabaja solo dentro de esta carpeta. No toques otros proyectos ni sistemas de la maquina.
- Idioma del proyecto: espanol en documentacion y mensajes; identificadores de codigo en ingles.
- Antes de implementar una pieza, confirma que su especificacion en `docs/` esta cerrada.
  Si hay una duda de diseno, pregunta al perito; no la resuelvas por tu cuenta.

## Reglas no negociables

1. **El perito decide.** Ningun agente cierra una fase, descarta evidencia ni emite
   conclusiones. Las puertas A1-A5 requieren aprobacion humana registrada en la bitacora.
2. **La IA no es fuente de hallazgos.** Todo hallazgo enlaza a la salida cruda de una
   herramienta validada. Sin ese enlace no puede entrar al dictamen.
3. **Evidencia original intocable.** Solo lectura siempre. Ningun codigo de analisis
   puede montar evidencia en modo escritura.
4. **Todo se registra.** Cada accion genera un evento en la bitacora encadenada: actor,
   herramienta, digest de la imagen, argv exacto, hashes de entrada y salida.
5. **Reproducibilidad.** Imagenes de herramientas referenciadas por `@sha256:`, nunca
   por tag. Prohibido `latest`.
6. **Nada de red en el analisis.** Los contenedores corren con `--network none`. Los
   datos de internet entran solo por la etapa de adquisicion remota (`docs/05`).
7. **Ninguna herramienta se usa en un caso sin validar** (ver `docs/06`). Los `ToolSpec`
   solo se obtienen de `ToolCatalog.spec()`. En desarrollo pueden correr sin validar,
   pero nunca sin digest, y quedan marcadas.
8. **El host nunca escribe en un directorio que controle un contenedor**, y toda
   recoleccion de salidas rechaza enlaces simbolicos y archivos especiales.
9. **La identidad nunca es un parametro.** Se deriva de una credencial verificada.
    Para construir y probar usa `DevIdentityVerifier` con `FORENSE_MODO=desarrollo`.
    WebAuthn es lo ultimo en implementarse (decision del perito): no lo adelantes ni
    bloquees otras ramas por el. Nunca quites la marca `desarrollo-sin-verificar`.
10. **Toda decision lee la bitacora con `verified_events()`.**
11. **El triage da pistas, no hallazgos.** Y todo dato citado en un hallazgo o en el
    dictamen pasa por la verificacion determinista (`docs/12`).
12. **Los limites de fondo se documentan, no se disimulan** (`docs/11`). No construyas
    evasion de bloqueos de moviles ni prometas acceso a datos cifrados sin clave.
13. Nunca subas evidencia, datos de casos ni secretos al repositorio.

## Estandares de codigo

- Python 3.12+, Pydantic v2 estricto, tipado completo, modelos de dominio inmutables.
- Errores de dominio especificos (`src/forense/domain/errors.py`); nada de `except Exception` mudo.
- Toda regla de integridad lleva una prueba que intenta violarla y verifica que el sistema lo detecta.
- `pytest` debe pasar antes de dar una tarea por terminada.

## Puntos abiertos que decide el perito (no asumir)

- Campos exactos de los formatos de cadena de custodia en Colombia (`docs/02`, seccion final).
- Proveedor de sellado de tiempo y firma digital (`docs/04`).
- Al actualizar un control, actualiza su estado en `docs/03-modelo-amenazas.md`.
- Tecnologia de la consola del perito (`src/forense/console/README.md`).
- Motor de flujos del orquestador: Temporal u otro (`src/forense/orchestrator/README.md`).
