# D04 — PLAN

1. Reutilizar el motor académico sin modificarlo; ejecutar en imagen Python 3.12.10 independiente.
2. Proteger el manifiesto con bloqueo exclusivo y sondear REC completos.
3. Verificar procedencia, publicar eventos atómicamente y reconstruir eventos ausentes.
4. Preparar pruebas unitarias e integración aislada con dos REC y duplicado, reinicio, recuperación y errores.
5. Documentar resultados observados y pruebas pendientes antes de revisión.

D04.1: construir desde remoto o, si no está accesible, desde git archive local; verificar metadatos y ejecutar la integración D04 cuando Docker esté disponible.

D04.2: implementar y probar política por hash, cuarentena, recuperación y publicación por stdin; después ejecutar integración aislada con proyecto configurable y documentar salidas reales.

Cierre: D04.2 se comunicó validada en integración real; consultar VALIDATION.md y sus límites. El segundo ciclo manual se detuvo tras dos intentos.
