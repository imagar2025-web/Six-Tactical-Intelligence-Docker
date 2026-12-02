-- Esquema reproducible para configurar relaciones y tipos en Power BI.
SELECT table_schema,table_name,column_name,data_type,is_nullable,numeric_precision,numeric_scale
FROM information_schema.columns WHERE table_schema IN ('gold','bi','operacion')
ORDER BY table_schema,table_name,ordinal_position;

SELECT tablename,indexdef FROM pg_indexes WHERE schemaname='gold' ORDER BY tablename;

SELECT * FROM operacion.ejecuciones ORDER BY inicio DESC;
SELECT * FROM operacion.replays ORDER BY sha256_rec;
