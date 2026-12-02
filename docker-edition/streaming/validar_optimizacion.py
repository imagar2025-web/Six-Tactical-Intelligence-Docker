"""Prueba sintética de no-op, ERROR mutable y recuperación de Bronze."""
import json
import os
from pathlib import Path
from pyspark.sql import SparkSession
from contrato import COLUMNAS_EVENTO
from persistencia import PersistenciaBronze

spark = SparkSession.builder.appName("optimizacion-d051-sintetica").getOrCreate()
spark.sparkContext.setLogLevel("WARN")
base = Path("/opt/six/data/validacion/d051_bronze")
if base.exists():
    raise ValueError("El escenario ya existe; conservar y usar otro proyecto")
base.mkdir(parents=True)
(base / "ingesta").mkdir()
registro = dict(sha256_rec="a"*64, sha256_json=None, ruta_rec="sintetico.rec", ruta_json=None, commit_parser="b"*40, sha256_parser="c"*64, fecha_utc="2026-12-01T00:00:00+00:00", estado="ERROR", error="Error sintético 1")
def guardar() -> None:
    temporal = base / "ingesta/temporal"
    temporal.write_text(json.dumps({"version":1,"registros":{registro["sha256_rec"]:registro}}), encoding="utf-8")
    temporal.replace(base / "ingesta/manifiesto.json")
def version(ruta: str) -> int:
    return spark.sql(f"DESCRIBE HISTORY delta.`{ruta}`").select("version").first().version
try:
    guardar()
    persistencia = PersistenciaBronze(spark, base)
    persistencia.aplicar(None, "inicial")
    primera = version(persistencia.control)
    persistencia.aplicar(None, "sin_cambios")
    assert version(persistencia.control) == primera
    registro.update(fecha_utc="2026-12-01T00:00:01+00:00", error="Error sintético 2")
    guardar()
    persistencia.aplicar(None, "error_actualizado")
    assert version(persistencia.control) == primera + 1
    assert spark.read.format("delta").load(persistencia.control).first().error == "Error sintético 2"
    import hashlib
    texto = '{"fixture_sintetica":true}'
    registro.update(sha256_json=hashlib.sha256(texto.encode()).hexdigest(), ruta_json="raw/"+"a"*64+".json", estado="PROCESADO", error=None)
    guardar()
    persistencia.aplicar(None, "pendiente_raw")
    assert persistencia.reconciliacion.pendientes
    evento = dict(registro, version_contrato=1, json_original=texto)
    eventos = spark.createDataFrame([tuple(evento[c.split()[0]] for c in COLUMNAS_EVENTO.split(", "))], COLUMNAS_EVENTO)
    os.environ["FALLO_ENTRE_MERGE"] = "1"
    try:
        persistencia.aplicar(eventos, "fallo_sintetico")
        raise AssertionError("No se produjo el fallo esperado")
    except RuntimeError as error:
        assert "Fallo sintético" in str(error)
    os.environ["FALLO_ENTRE_MERGE"] = "0"
    persistencia = PersistenciaBronze(spark, base)
    persistencia.aplicar(eventos, "recuperacion")
    raw_version, control_version = version(persistencia.raw), version(persistencia.control)
    persistencia.aplicar(eventos, "repeticion")
    assert version(persistencia.raw) == raw_version
    assert version(persistencia.control) == control_version
    assert spark.read.format("delta").load(persistencia.raw).count() == 1
    assert spark.read.format("delta").load(persistencia.control).first().estado_extraccion == "PROCESADO"
    print("OPTIMIZACION_D051_CORRECTA; datos exclusivamente sintéticos")
finally:
    spark.stop()
