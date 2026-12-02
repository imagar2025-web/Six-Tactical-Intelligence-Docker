"""Comprueba serving, tipos/claves y rollback tardío sin repetir Spark."""
import json
import os
import tempfile
from pathlib import Path
import psycopg2
import servicio

conexion = psycopg2.connect(host='postgres', dbname=os.environ['POSTGRES_DB'], user=os.environ['POSTGRES_USER'], password=os.environ['POSTGRES_PASSWORD'])
conexion.autocommit = True
with conexion.cursor() as cursor:
    cursor.execute("SELECT id,versiones FROM operacion.ejecuciones WHERE estado='PUBLICADO' ORDER BY fin DESC LIMIT 1")
    identificador, versiones = cursor.fetchone()
    cursor.execute('SELECT * FROM bi.dashboard_01')
    print('INDICADORES', cursor.fetchone())
    cursor.execute('SELECT * FROM bi.dashboard_02')
    print('COBERTURA', cursor.fetchall())
    cursor.execute('SELECT estado,count(*) FROM operacion.ejecuciones GROUP BY estado')
    print('EJECUCIONES', cursor.fetchall())
    cursor.execute("SELECT count(*) FROM operacion.replays WHERE publicacion='PUBLICADO'")
    print('REPLAYS_PUBLICADOS', cursor.fetchone()[0])
    cursor.execute("SELECT table_name,column_name,data_type,is_nullable FROM information_schema.columns WHERE table_schema='gold' ORDER BY table_name,ordinal_position")
    esquema = cursor.fetchall()
    (servicio.BASE / 'coordinador/esquema_postgres.json').write_text(json.dumps(esquema, indent=2))
    cursor.execute('SELECT * FROM bi.dashboard_01')
    antes = cursor.fetchone()
    for numero in range(1, 6):
        cursor.execute(f'SELECT * FROM bi.dashboard_0{numero}')
        cursor.fetchall()

# La quinta vista falla después de cargar los 16 objetos dentro de la transacción.
original = servicio.SCRIPTS
with tempfile.TemporaryDirectory() as temporal:
    destino = Path(temporal)
    (destino / 'postgres').mkdir()
    for numero in range(1, 6):
        nombre = f'consulta_0{numero}.sql'
        (destino / 'postgres' / nombre).write_text((original / 'postgres' / nombre).read_text() if numero < 5 else 'SELECT columna_inexistente FROM gold.dim_mapa')
    servicio.SCRIPTS = destino
    conexion.autocommit = False
    try:
        servicio.publicar(conexion, identificador, servicio.BASE / 'coordinador' / identificador, versiones)
        raise AssertionError('El fallo inyectado no se produjo')
    except psycopg2.errors.UndefinedColumn:
        pass
    finally:
        conexion.autocommit = True
        servicio.SCRIPTS = original
with conexion.cursor() as cursor:
    cursor.execute('SELECT * FROM bi.dashboard_01')
    assert cursor.fetchone() == antes
    cursor.execute('SELECT estado FROM operacion.ejecuciones WHERE id=%s', (identificador,))
    assert cursor.fetchone()[0] == 'PUBLICADO'
print('ROLLBACK_TARDIO_CORRECTO; CINCO_VISTAS_CONSULTABLES')
