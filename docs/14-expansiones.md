# Expansiones de la version 0.3.0

Ramas anadidas al arbol. Salvo la verificacion y el triage, estan **especificadas, sin codigo**.

| Rama | Agente | Estado |
| --- | --- | --- |
| Verificacion determinista antes de A4 y A5 | `verificacion` | Motor implementado y probado; integracion por construir |
| Triage por streaming y en paralelo | `triage` | Motor implementado y probado; integracion y YARA/Sigma por construir |
| Acceso a datos cifrados | `descifrado` | Especificado |
| Adquisicion logica de moviles | `adquisicion_movil` | Especificado |
| Nube efimera y Kubernetes | `nube_efimera` | Especificado |
| Firmware y UEFI | `firmware_uefi` | Especificado |
| Apoyo a la atribucion | `atribucion` | Especificado |
| Requerimientos a terceros | `requerimientos` | Especificado |
| Arquitecturas modernas (ARM64, Apple Silicon, VBS, Windows 11) | tareas nuevas en `memoria`, `adquisicion`, `windows`, `linux_mac` | Especificado |

## Notas de diseno

**Kubernetes en caliente.** Es una adquisicion remota: credenciales de solo lectura
aprobadas en A2, captura ordenada por volatilidad (pods y contenedores en ejecucion,
luego eventos, luego etcd, luego logs), respuesta cruda preservada con hash. Nunca se
ejecutan acciones que modifiquen el cluster.

**Firmware.** El volcado SPI por software (`flashrom`, `chipsec`) se ejecuta sobre el
equipo investigado y lo altera minimamente: documentarlo como la captura de RAM. Si se
sospecha de un firmware comprometido, el volcado por software puede no ser fiable y hace
falta un programador de hardware.

**Descifrado.** Solo tecnicas forenses sobre evidencia con autorizacion: claves que ya
estan en la memoria o en la evidencia, y recuperacion de contrasenas. Cuando no hay
acceso posible, el agente lo documenta como limite.

**Moviles.** Extraccion logica con el equipo desbloqueado. No se incluyen ni se
construiran tecnicas para evadir bloqueos.

**Requerimientos.** Borradores para que los tramite el abogado o la autoridad. Las
plantillas deben revisarse con un abogado antes de usarse.
