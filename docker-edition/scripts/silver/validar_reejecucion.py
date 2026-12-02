"""Compara cada tabla Silver actual con su versión anterior a la reejecución."""
import sys
from functools import reduce
from pyspark.sql import SparkSession, functions as F

version = int(sys.argv[1])
spark = SparkSession.builder.appName("idempotencia-silver").getOrCreate()
spark.sparkContext.setLogLevel("WARN")
claves = {
    "metadatos_partida_replay": ["sha256_rec"], "partidas": ["matchID"],
    "rondas": ["sha256_rec"], "equipos_ronda": ["sha256_rec", "indice_equipo"],
    "jugadores_ronda": ["sha256_rec", "indice_jugador"],
    "eventos": ["sha256_rec", "indice_evento"],
    "incidencias_calidad": ["sha256_rec", "regla"],
}
try:
    for nombre, campos in claves.items():
        ruta = "/opt/six/data/silver/" + nombre
        anterior = spark.read.format("delta").option("versionAsOf", version).load(ruta)
        actual = spark.read.format("delta").load(ruta)
        nulos = reduce(lambda a, b: a | b, [F.col(c).isNull() for c in campos])
        resumen = actual.agg(F.count("*").alias("filas"), F.countDistinct(F.struct(*campos)).alias("claves"), F.sum(F.when(nulos, 1).otherwise(0)).alias("nulos")).first()
        diferencias = actual.exceptAll(anterior).count() + anterior.exceptAll(actual).count()
        print("REEJECUCION", nombre, resumen.filas, resumen.claves, resumen.nulos or 0, diferencias, flush=True)
        assert resumen.filas == resumen.claves and not resumen.nulos and diferencias == 0
    spark.read.format("delta").load("/opt/six/data/silver/rondas").select("sha256_rec", "apto_resultados", "apto_composiciones", "apto_mapa_zona").show(truncate=False)
    spark.read.format("delta").load("/opt/six/data/silver/incidencias_calidad").groupBy("regla").count().orderBy("regla").show()
    print("IDEMPOTENCIA_D06_CORRECTA", flush=True)
finally:
    spark.stop()
