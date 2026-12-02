SELECT mapa_id, CASE WHEN COUNT(DISTINCT mapa)=1 THEN MIN(mapa) END mapa,
 COUNT(DISTINCT mapa) nombres_observados FROM silver_rondas
 WHERE mapa_id IS NOT NULL AND TRIM(mapa_id) <> '' GROUP BY mapa_id
