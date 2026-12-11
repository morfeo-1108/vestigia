# Anclaje legal de la integridad

Capas, de mayor a menor peso probatorio esperado:

1. **Sellado de tiempo certificado (RFC 3161)** sobre el hash de cabeza de la cadena, de
   forma periodica y al cierre del caso. Preferir una entidad de certificacion acreditada
   en Colombia (marco de la Ley 527 de 1999).
2. **Firma digital certificada del perito** sobre el dictamen y sobre el paquete de cierre
   (bitacora exportada + hashes).
3. **Autenticacion fuerte (WebAuthn)** en cada aprobacion A1-A5.
4. **Opcional:** anclaje del hash de cabeza en una blockchain publica. Solo el hash,
   nunca datos del caso. Es un respaldo adicional, no la base.

Pendiente del perito: elegir proveedor de sellado y de firma, y confirmar con un abogado
como se presentan estas pruebas en un proceso.
