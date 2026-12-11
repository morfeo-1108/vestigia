# Validacion de herramientas

Ninguna herramienta se usa en un caso sin un informe de validacion vigente para su
version exacta (digest de imagen).

## Proceso

1. Definir en `validation/cases.yaml` los casos de prueba: imagen de referencia,
   herramienta, argv y resultado esperado.
2. Imagenes de referencia: NIST CFReDS y Digital Corpora (descarga manual; no van al repositorio).
3. Ejecutar cada caso con el ejecutor de analisis real.
4. Comparar la salida con el resultado esperado.
5. Generar un informe por herramienta y digest: fecha, casos, resultado, hashes.
6. El orquestador rechaza herramientas sin informe aprobado.

Al cambiar el digest de una imagen, la validacion se repite.
