# Modelo de amenazas del dictamen

Como atacaria un abogado contrario el trabajo, que control responde y **en que estado
real esta ese control**. Un control "planeado" no protege nada todavia.

Estados: **Probado** (codigo + pruebas en este repositorio) · **Parcial** · **Planeado**.

| Ataque | Control | Estado | Donde |
| --- | --- | --- | --- |
| "La herramienta altero la evidencia" | Montaje `ro` + hash antes y despues con fallo cerrado | Parcial: logica probada con proceso simulado; sin probar con Podman real | `core/executor/analysis.py`, `tests/test_executor.py` |
| "No es la misma evidencia que se recogio" | Hash de adquisicion + custodia continua desde el ingreso | Planeado | `core/executor/acquisition.py`, `core/vault.py` |
| "Alguien modifico el registro despues" | Cadena de hashes verificada antes de cada decision | Parcial: probado en memoria; sin persistencia ni sello externo | `core/ledger.py`, `tests/test_ledger.py` |
| "Un administrador reescribio toda la cadena" | Sello de tiempo externo del hash de cabeza | Planeado | `docs/04` |
| "La hora no es confiable" | UTC obligatoria + fuente registrada + sello certificado | Parcial: UTC probada; sello planeado | `domain/models.py` |
| "La IA invento el hallazgo" | Hallazgo enlazado a salida cruda de herramienta | Planeado | `core/findings.py` |
| "El dictamen cita datos que no estan en la evidencia" | Verificacion determinista de cada dato contra la salida cruda | Parcial: motor probado; integracion en hallazgos y consola planeada | `core/verification.py`, `tests/test_verification.py` |
| "Se uso una herramienta sin validar en un caso real" | Marca en cada ejecucion + bloqueo de cierre | Probado (logica); el cierre aun no existe | `core/closing.py`, `tests/test_closing.py` |
| "La herramienta no es confiable" | Catalogo cerrado + informe de validacion por digest | Parcial: bloqueo probado; arnes de validacion planeado | `core/catalog.py`, `tests/test_catalog.py` |
| "No se puede reproducir" | Imagen por digest exacto + argv registrado | Probado (validacion de la referencia); ejecucion real sin probar | `domain/images.py` |
| "El perito no reviso, solo firmo" | Aprobacion por hallazgo atada al digest de lo revisado | Probado | `core/approvals.py`, `tests/test_approvals.py` |
| "No fue el perito quien aprobo" | Identidad derivada de credencial verificada | Parcial: la interfaz lo exige; solo existe el verificador de desarrollo, que marca sus aprobaciones. WebAuthn planeado para el final | `core/identity.py` |
| "Hubo contaminacion entre casos" | Una cadena y un espacio de trabajo por caso | Parcial: cadenas separadas probadas; boveda planeada | `core/ledger.py` |
| "La herramienta comprometio el laboratorio" | El host no escribe en el directorio del contenedor; se rechazan enlaces y archivos especiales; limites de recursos | Parcial: probado con proceso simulado; seccomp y cuota de disco planeados | `core/executor/analysis.py` |
| "El malware escapo" | Sandbox separado, sin red, sin acceso a la boveda | Planeado | `docs/05` |
| "Los datos de internet se alteraron o no se preservaron" | Adquisicion remota registrada, analisis sin red | Planeado | `docs/05`, `core/executor/remote.py` |

## Amenazas aun sin control definido

Hay que disenarlas antes de un piloto: host comprometido o administrador con privilegios,
cadena de suministro (imagenes y dependencias), inyeccion de instrucciones a los agentes
desde el contenido de la evidencia, gestion de secretos y claves, retencion y borrado,
respaldos y recuperacion, indisponibilidad y respuesta a incidentes.

Cada nueva pieza del sistema debe indicar a que fila responde y actualizar su estado.
