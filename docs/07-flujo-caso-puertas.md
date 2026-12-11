# Flujo de un caso y puertas de aprobacion

| Fase | Que ocurre | Puerta | Objeto cuyo digest se aprueba |
| --- | --- | --- | --- |
| 1. Apertura | Caso, objeto de la pericia, preguntas a responder | **A1** | Documento de alcance |
| 2. Plan | Agentes, herramientas y fuentes remotas por evidencia | **A2** | Plan |
| 3. Adquisicion e ingreso | Imagen, hash y triage en una pasada; ingreso a la boveda | **A3** | Registro de adquisicion |
| 4. Procesamiento | Agentes ejecutan; artefactos al motor de hallazgos | — | — |
| 5. Correlacion | Linea de tiempo; hallazgos relevantes y contradicciones | **A4** | Cada hallazgo |
| 6. Dictamen | Borrador con metodologia, versiones, hallazgos enlazados | **A5** | Dictamen |
| 7. Cierre | Hash final, sello de tiempo, exportacion | — | — |

Reglas (implementadas en `core/approvals.py` y `domain/models.py`):

- Una fase con puerta no avanza sin una `APROBACION` vigente en la bitacora.
- La aprobacion ata caso + puerta + `subject_digest` (SHA-256 canonico del objeto
  revisado). Si el objeto cambia, la aprobacion deja de valer.
- A4 exige `subject_id`: se aprueba hallazgo por hallazgo, viendo la salida cruda.
- Un `RECHAZO` posterior sobre el mismo objeto anula la aprobacion.
- La identidad de quien decide **no se pasa como parametro**: se deriva de una
  credencial verificada por un `IdentityVerifier`. Solo un `PERITO` puede decidir.
- Antes de confiar en una aprobacion se verifica la cadena completa; si esta rota, se
  bloquea.
- Un hallazgo sin ejecucion de herramienta que lo respalde no puede incluirse en el
  dictamen (por construir, `core/findings.py`).

**Identidad durante la construccion:** se usa `DevIdentityVerifier` con
`FORENSE_MODO=desarrollo`. No autentica; marca cada aprobacion como
`desarrollo-sin-verificar`. `assert_closable_as_real` (`core/closing.py`) impide cerrar
como real un caso con esas aprobaciones o con herramientas sin validar. WebAuthn se
implementa al final (`docs/08`, seccion 9).

**Verificacion determinista:** antes de A4 y de A5 se comprueba que cada dato citado
exista en la salida cruda (`docs/12`). Un dato no respaldado bloquea la aprobacion.
