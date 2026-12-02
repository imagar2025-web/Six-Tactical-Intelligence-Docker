"""Compara el contenido Gold actual con versiones anteriores a la repetición."""
import sys
from pyspark.sql import SparkSession, functions as F

version = int(sys.argv[1])
nombres = ["dim_partida", "dim_mapa", "dim_zona", "dim_operador", "dim_equipo", "dim_lado", "fact_ronda", "fact_ronda_equipo", "fact_jugador_ronda", "fact_composicion_ronda", "mart_composiciones", "mart_composiciones_mapa", "mart_composiciones_zona", "mart_equipos", "mart_operadores", "mart_cobertura_calidad"]
spark = SparkSession.builder.appName("idempotencia-gold-d07").getOrCreate()
spark.sparkContext.setLogLevel("WARN")
try:
    for nombre in nombres:
        ruta = "/opt/six/data/gold/" + nombre
        anterior = spark.read.format("delta").option("versionAsOf", version).load(ruta)
        actual = spark.read.format("delta").load(ruta)
        diferencias = actual.exceptAll(anterior).unionByName(anterior.exceptAll(actual)).agg(F.count("*").alias("diferencias"))
        resultado = actual.agg(F.count("*").alias("filas")).crossJoin(diferencias).first()
        print("GOLD_REEJECUCION", nombre, resultado.filas, resultado.diferencias, flush=True)
        assert resultado.diferencias == 0, nombre
    fallos = []
    for nombre in ("mart_composiciones", "mart_composiciones_mapa", "mart_composiciones_zona", "mart_equipos", "mart_operadores"):
        tabla = spark.read.format("delta").load("/opt/six/data/gold/" + nombre)
        denominador = F.col("victorias") + F.col("derrotas")
        incorrecta = ((denominador + F.col("excluidas")) != F.col("observaciones")) | ((denominador == 0) & F.col("win_rate").isNotNull()) | ((denominador > 0) & (F.col("win_rate").isNull() | (F.abs(F.col("win_rate") - F.try_divide(F.col("victorias"), denominador)) > 0.000000001)))
        fallos.append(tabla.agg(F.sum(F.when(incorrecta, 1).otherwise(0)).alias("incorrectas")).select(F.lit(nombre).alias("mart"), F.coalesce(F.col("incorrectas"), F.lit(0)).alias("incorrectas")))
    resultado_marts = fallos[0]
    for resto in fallos[1:]:
        resultado_marts = resultado_marts.unionByName(resto)
    for fila in resultado_marts.collect():
        print("WIN_RATE", fila.mart, fila.incorrectas, flush=True)
        assert fila.incorrectas == 0
    spark.read.format("delta").load("/opt/six/data/gold/mart_composiciones").select("lado", "observaciones", "victorias", "derrotas", "win_rate").orderBy("lado").show(truncate=False)
    spark.read.format("delta").load("/opt/six/data/gold/mart_operadores").select("lado", "oportunidades", "selecciones", "win_rate", "pick_rate").orderBy("lado", "selecciones").show(20, truncate=False)
    spark.read.format("delta").load("/opt/six/data/gold/mart_equipos").select("equipo", "lado", "observaciones", "victorias", "derrotas", "excluidas", "win_rate").show(truncate=False)
    print("IDEMPOTENCIA_GOLD_D07_CORRECTA", flush=True)
finally:
    spark.stop()
