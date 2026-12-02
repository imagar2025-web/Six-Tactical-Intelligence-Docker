"""Coordina aplicaciones secuenciales y confirma el serving en una transacción."""
import decimal
import fcntl
import json
import logging
import os
import signal
import subprocess
import threading
import uuid
from pathlib import Path
from typing import Iterator

import psycopg2
from psycopg2 import sql
from psycopg2.extras import Json, execute_values

BASE = Path('/opt/six/data')
SCRIPTS = Path('/opt/six/scripts')
SILVER = ['partidas', 'rondas', 'equipos_ronda', 'jugadores_ronda', 'incidencias_calidad', 'metadatos_partida_replay', 'eventos']
CLAVES = {
    'dim_partida': ['matchID'], 'dim_mapa': ['mapa_id'], 'dim_zona': ['mapa_id', 'site'],
    'dim_operador': ['operador_id'], 'dim_equipo': ['equipo'], 'dim_lado': ['lado'],
    'fact_ronda': ['sha256_rec'], 'fact_ronda_equipo': ['sha256_rec', 'indice_equipo'],
    'fact_jugador_ronda': ['sha256_rec', 'indice_jugador'], 'fact_composicion_ronda': ['sha256_rec', 'indice_equipo'],
    'mart_composiciones': ['lado', 'operadores'], 'mart_composiciones_mapa': ['lado', 'mapa_id', 'operadores'],
    'mart_composiciones_zona': ['lado', 'mapa_id', 'site', 'operadores'], 'mart_equipos': ['equipo', 'lado'],
    'mart_operadores': ['operador_id', 'lado'], 'mart_cobertura_calidad': ['matchID', 'mapa_id']}


def version_actual(tabla: str) -> int:
    """El volumen local conserva los commits; no se ejecuta VACUUM desde D08."""
    return max((int(p.stem) for p in (BASE / tabla / '_delta_log').glob('*.json') if p.stem.isdigit()), default=-1)


def ejecutar(comando: list[str], registro: Path) -> None:
    with registro.open('a') as salida:
        subprocess.run(comando, stdout=salida, stderr=subprocess.STDOUT, check=True)


def exportar(versiones: dict, directorio: Path) -> None:
    peticion = directorio / 'versiones.json'
    peticion.write_text(json.dumps(versiones))
    ejecutar(['/opt/spark/bin/spark-submit', '--conf', 'spark.driver.host=coordinador',
              str(SCRIPTS / 'coordinador/instantanea.py'), str(peticion), str(directorio)], directorio / 'spark.log')


def leer_filas(directorio: Path, tabla: str) -> Iterator[dict]:
    with (directorio / (tabla.replace('/', '_') + '.jsonl')).open() as archivo:
        for linea in archivo:
            yield json.loads(linea, parse_float=decimal.Decimal)


def tipo_postgres(tipo: object) -> str:
    if isinstance(tipo, dict):
        if tipo['type'] in ('array', 'map', 'struct'):
            return 'jsonb'
        raise ValueError(f'Tipo complejo no admitido: {tipo}')
    tipos = {'string': 'text', 'long': 'bigint', 'integer': 'integer', 'short': 'smallint',
             'byte': 'smallint', 'boolean': 'boolean', 'double': 'double precision',
             'float': 'real', 'date': 'date', 'timestamp': 'timestamptz', 'timestamp_ntz': 'timestamp'}
    if tipo.startswith('decimal('):
        return tipo.replace('decimal', 'numeric')
    return tipos[tipo]


def sincronizar_extraccion(conexion: object) -> None:
    """Refleja la fuente acreditada de D04 incluso antes de la llegada a Bronze."""
    ruta = BASE / 'ingesta/manifiesto.json'
    if not ruta.exists():
        return
    registros = json.loads(ruta.read_text())['registros']
    with conexion.cursor() as cursor:
        for registro in registros.values():
            cursor.execute('''INSERT INTO operacion.replays
                (sha256_rec,extraccion,bronze,silver,gold,publicacion,error)
                VALUES (%s,%s,'PENDIENTE','PENDIENTE','PENDIENTE','PENDIENTE',%s)
                ON CONFLICT (sha256_rec) DO UPDATE SET extraccion=excluded.extraccion''',
                (registro['sha256_rec'], registro['estado'], registro['error']))


def publicar(conexion: object, identificador: str, directorio: Path, versiones: dict) -> None:
    """Mantiene OID de tablas/vistas para BI; DELETE e INSERT son atómicos por MVCC."""
    with conexion:
        with conexion.cursor() as cursor:
            cursor.execute('CREATE SCHEMA IF NOT EXISTS gold; CREATE SCHEMA IF NOT EXISTS bi')
            for nombre, claves in CLAVES.items():
                campos = json.loads((directorio / f'gold_{nombre}.schema.json').read_text())['fields']
                columnas = [c['name'] for c in campos]
                definiciones = [sql.SQL('{} {} {}').format(sql.Identifier(c['name']), sql.SQL(tipo_postgres(c['type'])), sql.SQL('NOT NULL' if not c['nullable'] or (nombre.startswith(('dim_', 'fact_')) and c['name'] in claves) else '')) for c in campos]
                tabla = sql.Identifier('gold', nombre)
                cursor.execute(sql.SQL('CREATE TABLE IF NOT EXISTS {} ({})').format(tabla, sql.SQL(',').join(definiciones)))
                # NULLS NOT DISTINCT conserva nulos de los marts y garantiza su clave lógica.
                cursor.execute(sql.SQL('CREATE UNIQUE INDEX IF NOT EXISTS {} ON {} ({}) NULLS NOT DISTINCT').format(sql.Identifier('uq_' + nombre), tabla, sql.SQL(',').join(map(sql.Identifier, claves))))
                cursor.execute(sql.SQL('DELETE FROM {}').format(tabla))
                consulta = sql.SQL('INSERT INTO {} ({}) VALUES %s').format(tabla, sql.SQL(',').join(map(sql.Identifier, columnas))).as_string(conexion)
                lote = []
                cantidad = 0
                for fila in leer_filas(directorio, 'gold/' + nombre):
                    valores = []
                    for campo in campos:
                        valor = fila.get(campo['name'])
                        if valor is not None and isinstance(campo['type'], dict):
                            valor = Json(valor)
                        valores.append(valor)
                    lote.append(valores)
                    cantidad += 1
                    if len(lote) == 500:
                        execute_values(cursor, consulta, lote)
                        lote = []
                if lote:
                    execute_values(cursor, consulta, lote)
                cursor.execute(sql.SQL('SELECT count(*) FROM {}').format(tabla))
                if cursor.fetchone()[0] != cantidad:
                    raise ValueError('Recuento incompatible: ' + nombre)
                logging.info('PUBLICACION %s filas=%s version=%s', nombre, cantidad, versiones['gold/' + nombre])
            for numero in range(1, 6):
                consulta = (SCRIPTS / f'postgres/consulta_0{numero}.sql').read_text()
                cursor.execute(f'CREATE OR REPLACE VIEW bi.dashboard_0{numero} AS ' + consulta)
            cursor.execute("UPDATE operacion.ejecuciones SET estado='PUBLICADO', versiones=%s, fin=now(), error=NULL WHERE id=%s", (Json(versiones), identificador))
            cursor.execute("UPDATE operacion.replays SET bronze='CONFIRMADO', publicacion='PUBLICADO', error=NULL WHERE ejecucion=%s", (identificador,))


def main() -> None:
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
    os.environ['SIX_COORDINADO'] = '1'
    detener = threading.Event()
    signal.signal(signal.SIGTERM, lambda *_: detener.set())
    signal.signal(signal.SIGINT, lambda *_: detener.set())
    directorio_base = BASE / 'coordinador'
    directorio_base.mkdir(exist_ok=True)
    with (directorio_base / '.lock').open('a') as bloqueo:
        fcntl.flock(bloqueo, fcntl.LOCK_EX | fcntl.LOCK_NB)
        conexion = psycopg2.connect(host='postgres', dbname=os.environ['POSTGRES_DB'], user=os.environ['POSTGRES_USER'], password=os.environ['POSTGRES_PASSWORD'])
        conexion.autocommit = True
        with conexion.cursor() as cursor:
            cursor.execute('SELECT pg_try_advisory_lock(75008)')
            if not cursor.fetchone()[0]:
                raise RuntimeError('Ya existe un coordinador activo')
            cursor.execute('''CREATE SCHEMA IF NOT EXISTS operacion;
                CREATE TABLE IF NOT EXISTS operacion.ejecuciones (
                id text PRIMARY KEY, version_bronze bigint NOT NULL, estado text NOT NULL,
                inicio timestamptz NOT NULL DEFAULT now(), fin timestamptz, versiones jsonb, error text);
                CREATE TABLE IF NOT EXISTS operacion.replays (
                sha256_rec text PRIMARY KEY, extraccion text, bronze text, silver text, gold text,
                publicacion text, ejecucion text REFERENCES operacion.ejecuciones(id), error text)''')
            cursor.execute("UPDATE operacion.ejecuciones SET estado='ERROR', error='Ejecución interrumpida; se reintentará', fin=now() WHERE estado NOT IN ('PUBLICADO','ERROR')")
            # La publicación constituye evidencia de lectura del snapshot Bronze.
            cursor.execute("UPDATE operacion.replays SET bronze='CONFIRMADO' WHERE publicacion='PUBLICADO'")
        while not detener.is_set():
            identificador = None
            try:
                sincronizar_extraccion(conexion)
                version = version_actual('bronze/replays_raw')
                with conexion.cursor() as cursor:
                    cursor.execute("SELECT coalesce(max(version_bronze),-1) FROM operacion.ejecuciones WHERE estado='PUBLICADO'")
                    ultima = cursor.fetchone()[0]
                if version <= ultima:
                    detener.wait(15)
                    continue
                identificador = uuid.uuid4().hex
                directorio = directorio_base / identificador
                directorio.mkdir()
                versiones = {'bronze/replays_raw': version}
                with conexion.cursor() as cursor:
                    cursor.execute("INSERT INTO operacion.ejecuciones(id,version_bronze,estado) VALUES (%s,%s,'BRONZE')", (identificador, version))
                exportar(versiones, directorio)
                filas = list(leer_filas(directorio, 'bronze/replays_raw'))
                if not filas:
                    raise ValueError('Bronze sin datos confirmados')
                with conexion.cursor() as cursor:
                    for fila in filas:
                        cursor.execute("INSERT INTO operacion.replays VALUES (%s,'PROCESADO','CONFIRMADO','PENDIENTE','PENDIENTE','PENDIENTE',%s,NULL) ON CONFLICT (sha256_rec) DO UPDATE SET ejecucion=excluded.ejecucion,bronze='CONFIRMADO',silver='PENDIENTE',gold='PENDIENTE',publicacion='PENDIENTE',error=NULL", (fila['sha256_rec'], identificador))
                for capa, argumentos in [('silver', [str(version)]), ('gold', None)]:
                    with conexion.cursor() as cursor:
                        cursor.execute('UPDATE operacion.ejecuciones SET estado=%s WHERE id=%s', (capa.upper(), identificador))
                    if capa == 'gold':
                        argumentos = [str(versiones['silver/' + nombre]) for nombre in SILVER]
                    ejecutar(['sh', str(SCRIPTS / capa / 'ejecutar.sh'), *argumentos], directorio / 'spark.log')
                    nombres = SILVER if capa == 'silver' else CLAVES
                    for nombre in nombres:
                        versiones[capa + '/' + nombre] = version_actual(capa + '/' + nombre)
                        if versiones[capa + '/' + nombre] < 0:
                            raise ValueError('Tabla sin commit: ' + nombre)
                    (directorio / 'versiones_completadas.json').write_text(json.dumps(versiones, indent=2))
                    with conexion.cursor() as cursor:
                        cursor.execute(sql.SQL("UPDATE operacion.replays SET {}='COMPLETADO' WHERE ejecucion=%s").format(sql.Identifier(capa)), (identificador,))
                        cursor.execute('UPDATE operacion.ejecuciones SET versiones=%s WHERE id=%s', (Json(versiones), identificador))
                exportar({k: v for k, v in versiones.items() if k.startswith('gold/')}, directorio)
                with conexion.cursor() as cursor:
                    cursor.execute("UPDATE operacion.ejecuciones SET estado='PUBLICACION' WHERE id=%s", (identificador,))
                conexion.autocommit = False
                try:
                    publicar(conexion, identificador, directorio, versiones)
                finally:
                    conexion.autocommit = True
                logging.info('Ejecución publicada: %s Bronze=%s', identificador, version)
            except Exception as error:
                logging.exception('Fallo recuperable; se conserva el último serving confirmado')
                if conexion.closed:
                    raise
                conexion.rollback()
                conexion.autocommit = True
                if identificador:
                    with conexion.cursor() as cursor:
                        cursor.execute("UPDATE operacion.ejecuciones SET estado='ERROR',error=%s,fin=now() WHERE id=%s", (str(error), identificador))
                        cursor.execute('UPDATE operacion.replays SET error=%s WHERE ejecucion=%s', (str(error), identificador))
                detener.wait(60)


if __name__ == '__main__':
    main()
