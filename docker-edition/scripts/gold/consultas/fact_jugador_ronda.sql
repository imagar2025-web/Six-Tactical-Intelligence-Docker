SELECT j.sha256_rec,j.indice_jugador,j.teamIndex,j.username,j.operador_id,j.operador,
 e.equipo,e.lado,e.matchID,e.mapa_id,e.site,e.apto_resultados,e.apto_composiciones,
 e.apto_mapa_zona,e.resultado_valido FROM silver_jugadores_ronda j
 LEFT JOIN gold_fact_ronda_equipo e ON j.sha256_rec=e.sha256_rec AND j.teamIndex=e.indice_equipo
