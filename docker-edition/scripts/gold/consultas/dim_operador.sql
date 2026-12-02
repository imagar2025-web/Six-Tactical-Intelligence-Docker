SELECT operador_id, CASE WHEN COUNT(DISTINCT operador)=1 THEN MIN(operador) END operador,
 COUNT(DISTINCT operador) nombres_observados FROM silver_jugadores_ronda
 WHERE operador_id IS NOT NULL AND TRIM(operador_id) NOT IN ('','0') GROUP BY operador_id
