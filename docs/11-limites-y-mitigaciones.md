# Limites del ecosistema y como se mitigan

Hay dos clases de limite. Los **de ingenieria** se resuelven construyendo. Los **de
fondo** (matematicos, fisicos o legales) no los elimina ningun software: se mitigan con
procedimiento, y lo que queda debe decirse con claridad en el dictamen. Un perito que
promete lo imposible pierde credibilidad en audiencia.

| Limite | Clase | Mitigacion en el ecosistema | Lo que sigue sin poder hacerse |
| --- | --- | --- | --- |
| Datos cifrados (BitLocker, FileVault, LUKS, VeraCrypt) | De fondo | Agente `descifrado`: claves en RAM, hiberfil y pagefile; claves de recuperacion en la evidencia; diccionarios a partir del propio caso. Agente `adquisicion`: detectar cifrado activo y adquirir en vivo antes de apagar | Con equipo apagado, sin clave y con contrasena fuerte, no hay acceso |
| Moviles bloqueados | De fondo | Agente `adquisicion_movil`: extraccion logica con el equipo desbloqueado por su titular o por orden; respaldos existentes en PC o nube; `requerimientos` al proveedor | No se evaden bloqueos. La extraccion fisica de un equipo bloqueado depende de suites comerciales y del modelo |
| Hardware moderno (Secure Enclave, T2, Apple Silicon, VBS, Credential Guard) | De fondo | Adquisicion logica en vivo; perfiles ARM64 en `memoria`; documentar que secretos quedan protegidos por hardware | No hay imagen fisica descifrada de un Mac con Apple Silicon; los secretos aislados por VBS no aparecen en el volcado |
| Identificar a la persona | De fondo | Agente `atribucion`: indicios de uso, cruce de horarios con otras fuentes, deteccion de cuentas compartidas | La evidencia digital prueba cuenta y dispositivo. Quien estaba al teclado se prueba con otros medios |
| Datos borrados en SSD (TRIM) o sobrescritos | De fondo | Adquisicion inmediata; buscar copias en VSS, respaldos, nube, cache, memoria y otros dispositivos | Lo sobrescrito o recortado por TRIM no se recupera |
| Identidad detras de una direccion cripto | De fondo | Agente `cripto` traza hasta un exchange; `requerimientos` prepara la solicitud de datos del titular | Sin respuesta del exchange o con monederos sin custodia, solo hay indicios |
| Datos en nube y cuentas de terceros | Legal | Adquisicion remota con credenciales autorizadas; `requerimientos` de preservacion y entrega | Sin autorizacion ni orden, no se accede |
| Infraestructura efimera (contenedores, Kubernetes) | De ingenieria | Agente `nube_efimera`: captura en caliente ordenada por volatilidad | Lo destruido antes de la captura solo deja rastro en logs |
| Persistencia en firmware | De ingenieria | Agente `firmware_uefi`: volcado SPI y comparacion con el firmware del fabricante | Requiere acceso fisico y, a veces, un programador de hardware |
| Volumen de datos | De ingenieria | `triage` por streaming y en paralelo para priorizar; procesamiento por lotes | Depende del hardware: ver abajo |
| Fatiga del perito al revisar | De ingenieria | Agente `verificacion`: comprobacion literal de cada dato antes de A4 y A5 | La interpretacion sigue siendo humana |
| Adquisicion fisica | De ingenieria | Ejecutor de adquisicion con verificacion de bloqueo | Requiere bloqueador de escritura y adaptadores |

## Requisitos de hardware

Una VM en VirtualBox sirve para construir y probar con imagenes de referencia pequenas.
Para casos reales conviene un equipo dedicado:

- Linux instalado directamente (no VM), sin otros usos.
- 32 GB de RAM o mas; 8 nucleos o mas.
- NVMe para trabajo y discos separados para la boveda, con cifrado y respaldo.
- Bloqueador de escritura por hardware y adaptadores (SATA, NVMe, USB).
- Bolsas Faraday para moviles.
- Sin conexion a internet durante el analisis; la adquisicion remota va en un equipo o red aparte.
