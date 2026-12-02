SELECT lado, mapa_id, site, operadores, COUNT(*) observaciones,
 SUM(CASE WHEN resultado_valido = true THEN 1 ELSE 0 END) victorias,
 SUM(CASE WHEN resultado_valido = false THEN 1 ELSE 0 END) derrotas,
 SUM(CASE WHEN resultado_valido IS NULL THEN 1 ELSE 0 END) excluidas,
 CASE WHEN COUNT(resultado_valido)=0 THEN NULL ELSE
 SUM(CASE WHEN resultado_valido=true THEN 1.0 ELSE 0.0 END)/COUNT(resultado_valido) END win_rate
 FROM gold_fact_composicion_ronda WHERE apto_mapa_zona AND mapa_id IS NOT NULL AND site IS NOT NULL GROUP BY lado, mapa_id, site, operadores
