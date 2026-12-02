-- Optional local checks. Read only; not executed while preparing the project.
SELECT table_name, column_name, data_type, ordinal_position
FROM information_schema.columns
WHERE table_schema = 'bi'
  AND table_name IN ('dashboard_01','dashboard_02','dashboard_03','dashboard_04','dashboard_05')
ORDER BY table_name, ordinal_position;

SELECT * FROM bi.dashboard_01;
SELECT mapa_id, mapa, rondas, aptas_resultados, aptas_composiciones, aptas_mapa_zona, incidencias
FROM bi.dashboard_02;
SELECT lado, mapa_id, mapa, site, operadores::text AS operadores,
       observaciones, victorias, derrotas, win_rate,
       nombres_operadores::text AS nombres_operadores
FROM bi.dashboard_03 LIMIT 20;
SELECT operador_id, operador, lado, observaciones, observaciones_validas,
       victorias, derrotas, excluidas, win_rate, oportunidades, selecciones, pick_rate
FROM bi.dashboard_04 LIMIT 20;
SELECT equipo, lado, observaciones, victorias, derrotas, excluidas, win_rate
FROM bi.dashboard_05;
