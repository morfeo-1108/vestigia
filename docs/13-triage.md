# Triage por streaming y en paralelo

Implementado en `src/forense/core/triage.py`, con pruebas en `tests/test_triage.py`.

## Que hace

- **Durante la adquisicion (`scan_stream`):** en la misma lectura que calcula el SHA-256
  y escribe la imagen, busca patrones. Al terminar ya se sabe que priorizar.
- **Sobre una imagen ya adquirida (`scan_file_parallel`):** reparte el archivo en
  segmentos y los analiza en procesos separados.
- **Priorizacion (`prioritize`):** ordena las regiones del disco por el peso de sus pistas.

Reglas incluidas: correos, URL, .onion, direcciones cripto, claves privadas, notas de
rescate, herramientas de ataque, PowerShell codificado, webshells, borrado seguro, Tor.
Son un punto de partida: ampliar con reglas propias.

## Regla central

**El triage produce pistas, no hallazgos.** Sirve para decidir que particion o artefacto
procesar primero. Una pista solo llega al dictamen si despues una herramienta validada
la confirma y el perito la aprueba en A4.

## Limites conocidos

- Una coincidencia mas larga que el solapamiento (4096 bytes por defecto) que cruce el
  limite de un bloque queda truncada.
- Busca sobre bytes crudos: no ve dentro de archivos comprimidos o cifrados ni texto en
  UTF-16 (pendiente: reglas en ambas codificaciones).
- No sustituye el analisis completo: lo ordena.

## Por construir

- Integrarlo en el ejecutor de adquisicion.
- Reglas YARA y Sigma mediante las herramientas del catalogo (`yara`, `sigma-cli`, `hayabusa`).
- Extraccion masiva con `bulk-extractor`.
- Medir rendimiento con imagenes de varios cientos de GB.
