# Orden de construccion del arbol

Se construye completo, de la raiz a las hojas. No se omite ninguna rama.
Primero funciona el flujo de extremo a extremo en modo desarrollo; despues se cierran
la validacion formal y la seguridad de identidad.

## 1. Raiz

- [x] Dominio: modelos estrictos, errores, canonicalizacion, referencias de imagen
- [x] Bitacora encadenada con atomicidad en el repositorio + lectura verificada
- [x] Puertas de aprobacion atadas a digest e identidad verificada (interfaz)
- [x] Verificador de desarrollo (`DevIdentityVerifier`)
- [x] Ejecutor de analisis: comando, aislamiento de salidas, re-hash, limites (con proceso simulado)
- [x] Catalogo de herramientas con resolucion cerrada y modo desarrollo marcado
- [x] Control de cierre: `assert_closable_as_real`
- [x] Motor de verificacion determinista (`core/verification.py`)
- [x] Motor de triage por streaming y en paralelo (`core/triage.py`)
- [x] Locks de dependencias con hashes; manifiestos incluidos en el paquete
- [ ] Repositorio PostgreSQL de la bitacora, probado con concurrencia multiproceso
- [ ] Ejecutor de analisis con Podman rootless real + seccomp + cuota de disco
- [ ] Registro automatico de cada ejecucion en la bitacora
- [ ] Imagenes de herramientas construidas y fijadas por digest real
- [ ] Boveda de evidencia (`core/vault.py`)
- [ ] Cadena de custodia y exportacion de formularios (`core/custody.py`)
- [ ] Ejecutor de adquisicion, con triage en la misma pasada
- [ ] Adquisicion remota
- [ ] Cerrar `docs/02` contra los formatos colombianos

## 2. Tronco

- [ ] Motor de hallazgos, con verificacion determinista integrada (`core/findings.py`)
- [ ] Orquestador con flujos deterministas y las puertas A1-A5
- [ ] Consola del perito: datos respaldados y no respaldados a la vista

## 3. Ramas principales (modulos 1-6)

- [ ] procedimiento · adquisicion · triage · discos · windows · memoria

## 4. Ramas secundarias (modulos 5, 7-15)

- [ ] antiforense · descifrado · linux_mac · red · malware · web_nube
- [ ] correo_redes · moviles_iot · adquisicion_movil

## 5. Ramas de expansion

- [ ] nube_efimera · firmware_uefi · arquitecturas modernas (ARM64, Apple Silicon, VBS)

## 6. Copa

- [ ] linea_tiempo · cripto · verificacion · atribucion · requerimientos · dictamen

## 7. Prueba de eficacia de extremo a extremo (modo desarrollo)

- [ ] Caso completo con imagen de referencia de disco Windows
- [ ] Caso completo con volcado de memoria de referencia
- [ ] Caso completo con extraccion movil de referencia
- [ ] Caso completo con captura de red de referencia
- [ ] Comparar lo hallado contra la respuesta conocida; registrar aciertos y fallos

## 8. Validacion formal

- [ ] Arnes de validacion e informe por herramienta y digest (`docs/06`)
- [ ] Completar el modelo de amenazas (`docs/03`, seccion final)

## 9. Lo ultimo: seguridad de identidad y cierre legal

Por decision del perito, se implementa cuando el ecosistema ya sea funcional.
Sigue siendo requisito antes de usar evidencia real.

- [ ] `WebAuthnVerifier` que sustituya a `DevIdentityVerifier`
- [ ] Firma digital certificada del dictamen y sello de tiempo RFC 3161 (`docs/04`)
- [ ] Llamar a `assert_closable_as_real` en el cierre y la firma
- [ ] Revision juridica y procedimental local independiente
