# D04 — SPEC

Implementar un servicio residente de un único escritor que reutiliza `MotorIngesta` y publica eventos JSON por SHA-256 tras verificar el manifiesto y el JSON crudo. La entrada es REC publicado atómicamente; el origen se conserva. El contrato de salida incluye versión 1, hashes, rutas relativas, fecha UTC, procedencia del parser, estado y texto JSON íntegro. El procesamiento Spark Streaming y el parser en Git quedan excluidos. Estado: D04 cerrada con integración real comunicada; véase VALIDATION.md.

D04.1: compilar el parser en Docker desde el commit aprobado, registrar metadatos y verificar el binario generado; mantener conflicto ante hashes de parser distintos. El binario externo ya no se monta.

D04.2: aislamiento de errores con espera y límite persistente por hash, cuarentena sin retirar originales, recuperación manual con bloqueo y publicación desde stdin con hash verificado. La integración Docker se comunicó satisfactoria; el segundo ciclo de recuperación se detuvo antes del tercer intento.
