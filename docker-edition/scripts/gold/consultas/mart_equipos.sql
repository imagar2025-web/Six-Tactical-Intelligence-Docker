SELECT equipo, lado, COUNT(*) observaciones,
 SUM(CASE WHEN resultado_valido = true THEN 1 ELSE 0 END) victorias,
 SUM(CASE WHEN resultado_valido = false THEN 1 ELSE 0 END) derrotas,
 SUM(CASE WHEN resultado_valido IS NULL THEN 1 ELSE 0 END) excluidas,
 CASE WHEN COUNT(resultado_valido)=0 THEN NULL ELSE
 SUM(CASE WHEN resultado_valido=true THEN 1.0 ELSE 0.0 END)/COUNT(resultado_valido) END win_rate
 FROM gold_fact_ronda_equipo WHERE equipo IS NOT NULL AND lado IN ('Attack','Defense') GROUP BY equipo, lado
