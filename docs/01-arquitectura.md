# Arquitectura

```
Perito (aprueba A1-A5 y firma)
  └─ Consola del perito
      └─ Orquestador (propone planes; flujos deterministas)
          ├─ Agentes (23)
          │    procedimiento · adquisicion · discos · antiforense · windows · memoria
          │    linux_mac · red · malware · web_nube · correo_redes · moviles_iot
          │    descifrado · adquisicion_movil · nube_efimera · firmware_uefi
          │    transversales: triage · linea_tiempo · cripto · verificacion
          │                   atribucion · requerimientos · dictamen
          └─ Ejecutores de herramientas
               ├─ analisis   (aislado, solo lectura, sin red)
               ├─ adquisicion (acceso a dispositivos, bloqueo de escritura)
               └─ remota      (unica etapa con red; preserva respuestas crudas)
                   └─ Nucleo: boveda · custodia · bitacora · hallazgos
```

## Servicios del nucleo

| Servicio | Funcion | Codigo |
| --- | --- | --- |
| Bitacora inmutable | Registro encadenado por hash de cada accion | `core/ledger.py` |
| Cadena de custodia | Vista de la bitacora por evidencia; exporta formularios | `core/custody.py` |
| Boveda de evidencia | Originales e imagenes, solo lectura, hash al montar y desmontar | `core/vault.py` |
| Aprobaciones | Puertas A1-A5 atadas a digest | `core/approvals.py` |
| Identidad | Verificacion de quien aprueba (WebAuthn por construir) | `core/identity.py` |
| Catalogo | Resolucion cerrada de herramientas; modo desarrollo marcado | `core/catalog.py` |
| Verificacion | Comprobacion literal de cada dato citado, sin IA | `core/verification.py` |
| Triage | Pistas durante la adquisicion y en paralelo | `core/triage.py` |
| Cierre | Bloquea cerrar como real un caso con marcas de desarrollo | `core/closing.py` |
| Motor de hallazgos | Artefactos y eventos con enlace a su ejecucion de origen | `core/findings.py` |
| Ejecutor de analisis | Corre herramientas en contenedores aislados | `core/executor/analysis.py` |
| Ejecutor de adquisicion | Imagen de dispositivos y RAM | `core/executor/acquisition.py` |
| Adquisicion remota | Unica etapa con red; preserva respuestas crudas | `core/executor/remote.py` |

## Regla de dependencia

`domain` no depende de nada. `core` depende de `domain`. `agents` y `orchestrator`
dependen de `core`. Los agentes nunca ejecutan comandos fuera de un ejecutor y nunca
escriben en la bitacora salvo a traves de los servicios del nucleo.

## Stack propuesto (a confirmar por el perito)

| Componente | Propuesta |
| --- | --- |
| Lenguaje del nucleo | Python 3.12+, Pydantic v2 |
| Contenedores | Podman rootless, seccomp, sin red, raiz de solo lectura |
| Bitacora | PostgreSQL append-only + hash encadenado (`db/migrations/`) |
| Hallazgos | PostgreSQL + OpenSearch |
| Linea de tiempo | Plaso + Timesketch |
| Orquestacion | Temporal (flujos deterministas); las llamadas al modelo son actividades |
| Consola | Web local con WebAuthn |
