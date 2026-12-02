SELECT r.matchID,r.mapa_id,COUNT(*) rondas,
 SUM(CASE WHEN r.apto_resultados THEN 1 ELSE 0 END) aptas_resultados,
 SUM(CASE WHEN r.apto_composiciones THEN 1 ELSE 0 END) aptas_composiciones,
 SUM(CASE WHEN r.apto_mapa_zona THEN 1 ELSE 0 END) aptas_mapa_zona,
 SUM(COALESCE(i.incidencias,0)) incidencias FROM silver_rondas r LEFT JOIN
 (SELECT sha256_rec,COUNT(*) incidencias FROM silver_incidencias_calidad GROUP BY sha256_rec) i
 ON r.sha256_rec=i.sha256_rec GROUP BY r.matchID,r.mapa_id
