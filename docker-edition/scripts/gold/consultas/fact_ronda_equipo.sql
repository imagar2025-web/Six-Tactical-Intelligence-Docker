SELECT e.sha256_rec, e.indice_equipo, r.matchID, r.roundNumber,
 r.overtimeRoundNumber, r.mapa_id, r.mapa, r.site, e.name AS equipo, e.role AS lado,
 e.startingScore, e.score, e.won AS resultado_original, r.apto_resultados,
 r.apto_composiciones, r.apto_mapa_zona,
 CASE WHEN r.apto_resultados THEN e.won ELSE NULL END AS resultado_valido
 FROM silver_equipos_ronda e JOIN silver_rondas r ON e.sha256_rec=r.sha256_rec
