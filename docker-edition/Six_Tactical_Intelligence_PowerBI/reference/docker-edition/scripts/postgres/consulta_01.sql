SELECT (SELECT COUNT(*) FROM gold.dim_partida) partidas,
 (SELECT COUNT(*) FROM gold.fact_ronda) rondas,
 (SELECT COUNT(*) FROM gold.dim_mapa) mapas,
 (SELECT COUNT(*) FROM gold.dim_equipo) equipos,
 (SELECT COUNT(*) FROM gold.fact_composicion_ronda) composiciones_validas