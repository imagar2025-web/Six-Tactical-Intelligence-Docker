SELECT o.operador_id,COALESCE(d.operador,o.operador_id) operador,o.lado,o.observaciones,
 o.observaciones_validas,o.victorias,o.derrotas,o.excluidas,o.win_rate,o.oportunidades,o.selecciones,o.pick_rate
 FROM gold.mart_operadores o
 LEFT JOIN gold.dim_operador d ON o.operador_id=d.operador_id