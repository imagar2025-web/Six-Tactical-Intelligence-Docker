"""Compara Silver Scala con src/silver.py sobre la misma versión Bronze."""
import sys
from functools import reduce
from pyspark.sql import SparkSession, functions as F

# El módulo original se copia sin modificaciones a /tmp/silver_referencia.py.
from silver_referencia import transformar

VERSION = int(sys.argv[1])
HASH_R02 = "5f3d8ebc3221555cece77e381a35f32bcbe7f529b2738b293a5ccad481abd1a6"
spark = SparkSession.builder.appName("validacion-silver-scala").getOrCreate()
spark.sparkContext.setLogLevel("WARN")
claves = {
    "metadatos_partida_replay": ["sha256_rec"],
    "partidas": ["matchID"],
    "rondas": ["sha256_rec"],
    "equipos_ronda": ["sha256_rec", "indice_equipo"],
    "jugadores_ronda": ["sha256_rec", "indice_jugador"],
    "eventos": ["sha256_rec", "indice_evento"],
    "incidencias_calidad": ["sha256_rec", "regla"],
}
try:
    bronze = spark.read.format("delta").option("versionAsOf", VERSION).load("/opt/six/data/bronze/replays_raw")
    referencia = transformar(bronze)
    tablas = {n: spark.read.format("delta").load("/opt/six/data/silver/" + n) for n in claves}
    for nombre, campos in claves.items():
        actual, esperado = tablas[nombre], referencia[nombre]
        esquema_actual = [(c.name, c.dataType.simpleString()) for c in actual.schema]
        esquema_esperado = [(c.name, c.dataType.simpleString()) for c in esperado.schema]
        assert esquema_actual == esquema_esperado, (nombre, esquema_actual, esquema_esperado)
        nulos = reduce(lambda a, b: a | b, [F.col(c).isNull() for c in campos])
        metricas = actual.agg(F.count("*").alias("filas"), F.countDistinct(F.struct(*campos)).alias("claves"), F.sum(F.when(nulos, 1).otherwise(0)).alias("nulos")).first()
        diferencias = actual.exceptAll(esperado).count() + esperado.exceptAll(actual).count()
        print("RESULTADO", nombre, "filas", metricas.filas, "claves", metricas.claves, "nulos", metricas.nulos or 0, "diferencias", diferencias, flush=True)
        assert metricas.filas == metricas.claves and not metricas.nulos and diferencias == 0, nombre
    rondas = tablas["rondas"]
    incidencias = tablas["incidencias_calidad"]
    r02 = rondas.where(F.col("sha256_rec") == HASH_R02).select("apto_resultados", "apto_composiciones", "apto_mapa_zona").collect()
    assert len(r02) == 1 and not r02[0].apto_resultados and not r02[0].apto_mapa_zona
    assert incidencias.where((F.col("sha256_rec") == HASH_R02) & (F.col("regla") == "DQ-006")).count() == 1
    for nombre in ("metadatos_partida_replay", "rondas"):
        assert bronze.select("sha256_rec").exceptAll(tablas[nombre].select("sha256_rec")).count() == 0
        assert tablas[nombre].select("sha256_rec").exceptAll(bronze.select("sha256_rec")).count() == 0
    for nombre in ("equipos_ronda", "jugadores_ronda", "eventos", "incidencias_calidad"):
        assert tablas[nombre].select("sha256_rec").join(rondas.select("sha256_rec"), "sha256_rec", "left_anti").limit(1).count() == 0
    assert rondas.where(F.col("apto_composiciones") & ~F.col("apto_resultados") | F.col("apto_mapa_zona") & ~F.col("apto_resultados")).limit(1).count() == 0
    print("VALIDACION_D06_CORRECTA", VERSION, "R02_DQ-006", flush=True)
finally:
    spark.stop()
