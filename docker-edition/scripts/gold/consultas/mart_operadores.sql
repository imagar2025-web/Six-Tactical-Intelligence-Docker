WITH seleccion AS (
 SELECT operador_id,lado,COUNT(*) observaciones,COUNT(resultado_valido) observaciones_validas,
 SUM(CASE WHEN resultado_valido=true THEN 1 ELSE 0 END) victorias,
 SUM(CASE WHEN resultado_valido=false THEN 1 ELSE 0 END) derrotas,
 SUM(CASE WHEN resultado_valido IS NULL THEN 1 ELSE 0 END) excluidas
 FROM gold_fact_jugador_ronda WHERE operador_id IS NOT NULL AND TRIM(operador_id) NOT IN ('','0')
 AND lado IN ('Attack','Defense') GROUP BY operador_id,lado),
 oportunidades AS (SELECT lado,COUNT(*) oportunidades FROM gold_fact_composicion_ronda GROUP BY lado),
 selecciones_validas AS (SELECT lado,operador_id,COUNT(*) selecciones FROM
 (SELECT lado,explode(operadores) operador_id FROM gold_fact_composicion_ronda)
 GROUP BY lado,operador_id)
 SELECT s.*, CASE WHEN observaciones_validas=0 THEN NULL ELSE victorias*1.0/observaciones_validas END win_rate,
 o.oportunidades, v.selecciones,
 CASE WHEN o.oportunidades IS NULL OR o.oportunidades=0 THEN NULL ELSE COALESCE(v.selecciones,0)*1.0/o.oportunidades END pick_rate
 FROM seleccion s LEFT JOIN oportunidades o ON s.lado=o.lado
 LEFT JOIN selecciones_validas v ON s.lado=v.lado AND s.operador_id=v.operador_id
