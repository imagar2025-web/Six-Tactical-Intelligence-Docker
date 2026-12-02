"""API local para recepción de replays y lectura del serving D08."""
import fcntl
import hashlib
import json
import os
import re
import tempfile
from pathlib import Path

import psycopg2
from psycopg2.extras import RealDictCursor
from fastapi import FastAPI, File, UploadFile
from fastapi.responses import JSONResponse
from cargar_rec import publicar

BASE = Path('/opt/six/data')
ENTRADA = BASE / 'landing/rec'
TEMPORALES = BASE / 'ingesta/temporales_rec'
MAXIMO = int(os.getenv('SIX_MAX_REC_BYTES', '104857600'))
app = FastAPI(title='Six Tactical Intelligence API')


def conectar():
    return psycopg2.connect(host='postgres', dbname=os.environ['POSTGRES_DB'], user=os.environ['SIX_API_DB_USER'], password=os.environ['SIX_API_DB_PASSWORD'], connect_timeout=3)


def consultar(sentencia: str, parametros: tuple = ()) -> list:
    with conectar() as conexion:
        conexion.set_session(readonly=True)
        with conexion.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(sentencia, parametros)
            return cursor.fetchall()


@app.get('/api/health')
def salud():
    try:
        consultar('SELECT 1')
        ejecuciones = consultar('SELECT estado, inicio, fin, error FROM operacion.ejecuciones ORDER BY inicio DESC LIMIT 1')
        return {'api': 'available', 'database': 'available', 'pipeline': ejecuciones[0] if ejecuciones else None}
    except psycopg2.Error:
        return JSONResponse(status_code=503, content={'api': 'available', 'database': 'unavailable', 'pipeline': None})


@app.get('/api/overview')
def indicadores():
    return consultar('SELECT * FROM bi.dashboard_01')[0]


@app.get('/api/replays')
def replays():
    return consultar('SELECT sha256_rec, extraccion, bronze, silver, gold, publicacion, ejecucion, error FROM operacion.replays ORDER BY sha256_rec LIMIT %s', (500,))


@app.get('/api/executions')
def ejecuciones():
    return consultar('SELECT id, version_bronze, estado, inicio, fin, error FROM operacion.ejecuciones ORDER BY inicio DESC LIMIT %s', (100,))


def registrar(archivo: UploadFile) -> dict:
    nombre = archivo.filename or ''
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._ -]{0,199}\.rec', nombre, flags=re.IGNORECASE) or '..' in nombre:
        return {'name': nombre, 'status': 'error', 'message': 'Invalid REC filename.'}
    resumen = hashlib.sha256()
    cantidad = 0
    with tempfile.TemporaryFile() as copia:
        while True:
            bloque = archivo.file.read(1024 * 1024)
            if not bloque:
                break
            cantidad += len(bloque)
            if cantidad > MAXIMO:
                return {'name': nombre, 'status': 'error', 'message': 'File exceeds the configured size limit.'}
            resumen.update(bloque)
            copia.write(bloque)
        if cantidad == 0:
            return {'name': nombre, 'status': 'error', 'message': 'Empty file.'}
        huella = resumen.hexdigest()
        ENTRADA.mkdir(parents=True, exist_ok=True)
        TEMPORALES.mkdir(parents=True, exist_ok=True)
        with (TEMPORALES / '.api.lock').open('a') as bloqueo:
            fcntl.flock(bloqueo, fcntl.LOCK_EX)
            # La comprobación de contenido incluye archivos recibidos aún no procesados.
            for existente in ENTRADA.iterdir():
                if existente.is_file() and not existente.is_symlink() and existente.suffix.lower() == '.rec':
                    with existente.open('rb') as origen:
                        if hashlib.file_digest(origen, 'sha256').hexdigest() == huella:
                            return {'name': nombre, 'sha256': huella, 'status': 'duplicate', 'message': 'Replay already received.'}
            manifiesto = BASE / 'ingesta/manifiesto.json'
            if manifiesto.exists() and huella in json.loads(manifiesto.read_text(encoding='utf-8'))['registros']:
                return {'name': nombre, 'sha256': huella, 'status': 'duplicate', 'message': 'Replay already registered.'}
            copia.seek(0)
            try:
                publicar(copia, nombre, huella, ENTRADA, TEMPORALES)
            except FileExistsError:
                return {'name': nombre, 'sha256': huella, 'status': 'error', 'message': 'Filename already exists.'}
        return {'name': nombre, 'sha256': huella, 'status': 'received', 'message': 'Received; awaiting extraction.'}


@app.post('/api/replays/upload')
def cargar(archivos: list[UploadFile] = File(..., alias='files')):
    resultados = []
    for archivo in archivos:
        try:
            resultados.append(registrar(archivo))
        except (OSError, ValueError, json.JSONDecodeError):
            resultados.append({'name': archivo.filename, 'status': 'error', 'message': 'Unable to receive file.'})
        finally:
            archivo.file.close()
    return {'results': resultados}
