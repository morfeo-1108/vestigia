# Prompt para Claude Code

Pega este texto en Claude Code dentro de esta carpeta.

```text
Vas a construir este ecosistema forense completo. Antes de escribir codigo:

1. Lee CLAUDE.md y todos los archivos de docs/ en orden (00 a 14). Son la
   especificacion y sus reglas son obligatorias.
2. Crea el entorno e instala con los locks:
   python3 -m venv .venv && source .venv/bin/activate
   pip install --require-hashes -r requirements/dev.lock
   pip install --no-deps -e . && pytest
   Deben pasar todas las pruebas. Si alguna falla, detente y reportalo.
3. Revisa que hay en esta maquina: version de Python, Podman (rootless),
   PostgreSQL. Dime que falta e instalalo solo con mi confirmacion.
4. Haz un commit inicial con el estado recibido.

Despues construye siguiendo docs/08-orden-construccion.md, de la raiz a la
copa, sin omitir ramas y sin plantear un MVP: se construye el arbol completo.

Prioridad: primero el flujo completo funcionando de extremo a extremo con
imagenes de referencia (adquisicion -> triage -> analisis -> hallazgos ->
verificacion determinista -> linea de tiempo -> dictamen). La validacion
formal por herramienta, WebAuthn, firma y sello de tiempo van despues de que
el flujo funcione.

Reglas de trabajo:
- Trabaja solo dentro de esta carpeta. No toques otros proyectos ni
  servicios de esta VM.
- Usa FORENSE_MODO=desarrollo: DevIdentityVerifier para aprobar y catalogo
  que permite herramientas con digest aun sin validar. Ambas cosas quedan
  marcadas en la bitacora; no quites esas marcas.
- Avanza por bloques. Al terminar cada bloque: ejecuta pytest, actualiza las
  casillas de docs/08, el estado de cada control en docs/03 y las tablas de
  docs/10 y docs/14, haz commit y muestrame un resumen antes de seguir.
- Cada regla de integridad lleva una prueba que intenta violarla.
- Lo que hoy esta probado solo con procesos simulados (ejecutor) pruebalo
  con Podman real y una imagen inocua fijada por digest. La migracion SQL
  pruebala contra PostgreSQL real, incluida la concurrencia multiproceso.
- Nunca inventes digests, versiones, hashes ni resultados de validacion.
- No marques nada como hecho sin una prueba que lo demuestre. Distingue
  siempre "probado con simulacion" de "probado en entorno real".
- Respeta docs/11: no prometas ni construyas lo que es un limite de fondo.
  No implementes evasion de bloqueos de moviles.
- Las decisiones de la seccion "Puntos abiertos que decide el perito" de
  CLAUDE.md me las preguntas a mi; no las asumas.
- No uses evidencia real ni datos de casos. Usa imagenes de referencia
  publicas (NIST CFReDS, Digital Corpora) y dime cuales descargar.

Empieza por los pasos 1 a 4 y presentame tu plan del primer bloque antes de
escribir codigo.
```

Para retomar en otra sesion: "Continua con el siguiente bloque de docs/08".
