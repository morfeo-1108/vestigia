# Ejecutores de herramientas

Tres caminos con riesgos distintos. No comparten codigo de ejecucion.

## 1. Ejecutor de analisis (`core/executor/analysis.py`)

Implementado y probado con un proceso simulado. **Sin probar con Podman real.**

- Imagen por digest exacto (`nombre@sha256:<64 hex>`); se rechaza tag, sufijo o digest invalido.
- Solo se obtiene un `ToolSpec` a traves de `ToolCatalog.spec()`. Version y digest son
  obligatorios siempre. Sin informe de validacion solo corre con `FORENSE_MODO=desarrollo`,
  y la ejecucion queda marcada como `herramienta-sin-validar` en el `ToolRun` y la bitacora.
- `--network none`, `--read-only`, `--cap-drop ALL`, `no-new-privileges`, limites de
  memoria, CPU y procesos, `/tmp` como tmpfs acotado y sin ejecucion.
- Cada evidencia debe ser un archivo regular (no enlace) y se monta en `/evidence/<n>` en `ro`.
- Directorio de trabajo vacio con dos subdirectorios:
  - `out/`: unico montaje con escritura. **El host nunca escribe aqui.**
  - `logs/`: stdout y stderr. Solo lo toca el host; el contenedor no lo ve.
- stdout y stderr van directo a disco con limite de tamano; al excederlo se mata el proceso.
- Al recolectar `out/` se rechazan enlaces simbolicos y archivos especiales (fallo
  cerrado) y se aplica un limite de tamano total.
- La evidencia se hashea antes y despues, tambien si la herramienta fallo. Si cambia:
  `EvidenceTamperingError`. Ambos hashes quedan en el `ToolRun`.

Pendiente: pruebas de integracion con Podman rootless y una imagen inocua, perfil
seccomp, cuota de disco de `out/` durante la ejecucion (hoy solo se verifica al final),
registro automatico del `ToolRun` en la bitacora, snapshots inmutables de la evidencia.

## 2. Ejecutor de adquisicion (`core/executor/acquisition.py`) — por construir

- Necesita acceso al dispositivo crudo: no puede ser rootless ni aislado igual.
- Requiere bloqueador de escritura por hardware o, como minimo, por software
  (dispositivo marcado solo lectura a nivel de kernel) verificado antes de leer.
- Registra: dispositivo, modelo, numero de serie, tamano, herramienta, parametros,
  hash durante la lectura y hash de verificacion de la imagen.
- La captura de RAM en vivo altera el sistema objetivo y debe documentarlo (RFC 3227).
- Siempre requiere aprobacion A3.

## 3. Adquisicion remota (`core/executor/remote.py`) — por construir

Los agentes `cripto`, `web_nube` y `correo_redes` necesitan datos de internet, y el
ejecutor de analisis no tiene red. Habilitar red en el analisis romperia el aislamiento;
hacerlo por fuera romperia la trazabilidad. Por eso existe esta etapa separada:

1. El orquestador propone que fuentes consultar y con que parametros.
2. El perito lo aprueba (entra en el plan, puerta A2).
3. La etapa remota hace la consulta con red restringida a los destinos aprobados y sin
   acceso a la boveda de otros casos.
4. Preserva la **respuesta cruda** completa, con URL o endpoint, parametros, hora UTC,
   y hash; registra un evento `ADQUISICION_REMOTA`.
5. La respuesta ingresa a la boveda como evidencia.
6. El analisis corre despues, sin red, sobre esa copia.

Las credenciales de las fuentes nunca se guardan en el repositorio ni en la bitacora.

## Sandbox de malware — por construir

Entorno separado para analisis dinamico (CAPE). Sin acceso a la boveda ni a la red real.
