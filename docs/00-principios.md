# Principios de diseno

El sistema existe para que el dictamen resista un contrainterrogatorio: cada hallazgo
debe poder reproducirse paso a paso sin la IA.

1. **El perito decide, los agentes ejecutan.**
2. **La IA nunca es la fuente del hallazgo.** Prioriza, correlaciona, explica y redacta borradores.
3. **Evidencia original intocable.** Copias verificadas por hash, montadas en solo lectura.
4. **Trazabilidad total.** Quien aprobo, herramienta, digest, argv, hora, hashes de entrada y salida.
5. **Reproducibilidad.** Herramientas en contenedores fijados por digest.
6. **Aislamiento.** Analisis sin red; el malware solo corre en un sandbox separado.
7. **Validacion de herramientas** contra imagenes de referencia antes de usarlas en casos (ISO/IEC 27041).

Referencias: ISO/IEC 27037, 27041, 27042, 27043; NIST SP 800-86; RFC 3227.
