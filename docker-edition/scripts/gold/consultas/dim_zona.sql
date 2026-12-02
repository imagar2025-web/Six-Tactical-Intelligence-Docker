SELECT mapa_id, site FROM silver_rondas WHERE mapa_id IS NOT NULL
 AND TRIM(mapa_id) <> '' AND site IS NOT NULL AND TRIM(site) <> '' GROUP BY mapa_id, site
