#!/bin/sh
set -eu
export PGPASSWORD="$POSTGRES_PASSWORD"
psql -v ON_ERROR_STOP=1 -h postgres -U "$POSTGRES_USER" -d "$POSTGRES_DB" -v clave="$SIX_API_DB_PASSWORD" <<'SQL'
SELECT 'CREATE ROLE six_api LOGIN' WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname='six_api')\gexec
ALTER ROLE six_api PASSWORD :'clave';
GRANT CONNECT ON DATABASE :"DBNAME" TO six_api;
GRANT USAGE ON SCHEMA operacion, bi TO six_api;
GRANT SELECT ON operacion.replays, operacion.ejecuciones, bi.dashboard_01 TO six_api;
SQL
