WITH agregado AS (SELECT c.lado,c.mapa_id,COALESCE(m.mapa,'Nombre no disponible') mapa,c.site,
 c.operadores,
 COUNT(*) observaciones, SUM(CASE WHEN c.resultado_valido=true THEN 1 ELSE 0 END) victorias,
 SUM(CASE WHEN c.resultado_valido=false THEN 1 ELSE 0 END) derrotas,
 SUM(CASE WHEN c.resultado_valido=true THEN 1.0 ELSE 0.0 END)/NULLIF(COUNT(c.resultado_valido),0) win_rate
 FROM gold.fact_composicion_ronda c
 LEFT JOIN gold.dim_mapa m ON c.mapa_id=m.mapa_id
 GROUP BY c.lado,c.mapa_id,m.mapa,c.site,c.operadores)
 SELECT a.*, (SELECT jsonb_agg(COALESCE(d.operador,x.operador_id) ORDER BY x.posicion)
 FROM jsonb_array_elements_text(a.operadores) WITH ORDINALITY AS x(operador_id,posicion)
 LEFT JOIN gold.dim_operador d ON d.operador_id=x.operador_id) nombres_operadores
 FROM agregado a