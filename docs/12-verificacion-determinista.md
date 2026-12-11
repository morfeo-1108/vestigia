# Verificacion determinista

Implementada en `src/forense/core/verification.py`, con pruebas en `tests/test_verification.py`.

## Que hace

Antes de la puerta A4, y otra vez sobre el dictamen completo antes de A5, comprueba por
programa que cada dato verificable citado exista **literalmente** en la salida cruda de
alguna herramienta. No interviene ningun modelo: es busqueda por bytes.

Datos que reconoce: IPv4, MD5, SHA-1, SHA-256, correos, URL, fechas con hora, rutas de
Windows y Unix, claves de registro, direcciones MAC, direcciones de Ethereum y Bitcoin,
y direcciones .onion.

- Busca en UTF-8 y UTF-16LE (salida habitual de herramientas de Windows).
- Hashes, direcciones hexadecimales y MAC se comparan sin distinguir mayusculas; lo demas, exacto.
- Devuelve, por cada dato, en que salida y en que posicion aparece.
- Un texto sin ningun dato verificable **no** se da por respaldado: se marca para revision.

## Como se integra (por construir)

1. El motor de hallazgos guarda, por hallazgo, las salidas crudas en que se apoya.
2. Al proponer un hallazgo se ejecuta `verify_text(texto, salidas)`.
3. La consola muestra cada dato en verde (respaldado, con enlace a la posicion) o en
   rojo (no respaldado).
4. Un hallazgo con datos en rojo no puede aprobarse en A4 hasta corregirlo.
5. El dictamen se verifica entero contra las salidas de todos los hallazgos aprobados.

## Lo que NO garantiza

- Que la interpretacion sea correcta: solo que los datos no fueron inventados ni alterados.
- Datos reformateados: una fecha en otro huso o formato no coincidira. Citar tal como
  la entrega la herramienta.
- Datos fuera de los tipos reconocidos (nombres, cantidades, texto libre).
- IPv6 (pendiente).
