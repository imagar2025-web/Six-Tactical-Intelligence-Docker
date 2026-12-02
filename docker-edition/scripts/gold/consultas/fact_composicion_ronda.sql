SELECT e.sha256_rec,e.indice_equipo,e.matchID,e.mapa_id,e.site,e.lado,
 e.apto_mapa_zona,e.resultado_valido,sort_array(collect_set(j.operador_id)) AS operadores
 FROM gold_fact_ronda_equipo e JOIN silver_jugadores_ronda j
 ON e.sha256_rec=j.sha256_rec AND e.indice_equipo=j.teamIndex
 WHERE e.apto_composiciones AND e.resultado_valido IS NOT NULL AND e.lado IN ('Attack','Defense')
 GROUP BY e.sha256_rec,e.indice_equipo,e.matchID,e.mapa_id,e.site,e.lado,e.apto_mapa_zona,e.resultado_valido
 HAVING COUNT(*)=5 AND COUNT(DISTINCT j.operador_id)=5
 AND SUM(CASE WHEN j.operador_id IS NULL OR TRIM(j.operador_id) IN ('','0') THEN 1 ELSE 0 END)=0
