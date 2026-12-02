"""Contrasta Gold con las consultas originales y comprueba reglas del MVP."""
import json
from functools import reduce
from pathlib import Path
import sys
from pyspark.sql import SparkSession, functions as F

HASH_R02 = "5f3d8ebc3221555cece77e381a35f32bcbe7f529b2738b293a5ccad481abd1a6"
entradas = ["partidas", "rondas", "equipos_ronda", "jugadores_ronda", "incidencias_calidad", "metadatos_partida_replay", "eventos"]
versiones = [int(x) for x in sys.argv[2:]]
if len(versiones) != len(entradas):
    raise ValueError("Se requieren siete versiones Silver")
claves = {
    "dim_partida": ["matchID"], "dim_mapa": ["mapa_id"], "dim_zona": ["mapa_id", "site"],
    "dim_operador": ["operador_id"], "dim_equipo": ["equipo"], "dim_lado": ["lado"],
    "fact_ronda": ["sha256_rec"], "fact_ronda_equipo": ["sha256_rec", "indice_equipo"],
    "fact_jugador_ronda": ["sha256_rec", "indice_jugador"], "fact_composicion_ronda": ["sha256_rec", "indice_equipo"],
    "mart_composiciones": ["lado", "operadores"], "mart_composiciones_mapa": ["lado", "mapa_id", "operadores"],
    "mart_composiciones_zona": ["lado", "mapa_id", "site", "operadores"], "mart_equipos": ["equipo", "lado"],
    "mart_operadores": ["operador_id", "lado"], "mart_cobertura_calidad": ["matchID", "mapa_id"],
}
notebook = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
celdas = ["".join(c["source"]) for c in notebook["cells"] if c["cell_type"] == "code"]
celda = [c for c in celdas if "vistas = {" in c and "mart_cobertura_calidad" in c]
assert len(celda) == 1
entorno = {"silver": "__SILVER__", "gold": "__GOLD__"}
exec(compile(celda[0], sys.argv[1], "exec"), entorno)
consultas = entorno["vistas"]
assert set(consultas) == set(claves)
spark = SparkSession.builder.appName("validacion-gold-d07").getOrCreate()
spark.sparkContext.setLogLevel("WARN")
try:
    for nombre, version in zip(entradas, versiones):
        spark.read.format("delta").option("versionAsOf", version).load("/opt/six/data/silver/" + nombre).createOrReplaceTempView("ref_silver_" + nombre)
    for nombre, consulta in consultas.items():
        consulta = consulta.replace("__SILVER__.", "ref_silver_").replace("__GOLD__.", "ref_gold_")
        esperado = spark.sql(consulta)
        esperado.createOrReplaceTempView("ref_gold_" + nombre)
        actual = spark.read.format("delta").load("/opt/six/data/gold/" + nombre)
        assert [(c.name, c.dataType.simpleString()) for c in actual.schema] == [(c.name, c.dataType.simpleString()) for c in esperado.schema], nombre
        campos = claves[nombre]
        nulos = reduce(lambda a, b: a | b, [F.col(c).isNull() for c in campos])
        resumen = actual.agg(F.count("*").alias("filas"), F.countDistinct(F.struct(*campos)).alias("claves"), F.sum(F.when(nulos, 1).otherwise(0)).alias("nulos"))
        diferencias = actual.exceptAll(esperado).unionByName(esperado.exceptAll(actual)).agg(F.count("*").alias("diferencias"))
        resultado = resumen.crossJoin(diferencias).first()
        print("GOLD_RESULTADO", nombre, resultado.filas, resultado.claves, resultado.nulos or 0, resultado.diferencias, flush=True)
        assert resultado.filas == resultado.claves and resultado.diferencias == 0, nombre
        if nombre.startswith("dim_") or nombre.startswith("fact_"):
            assert not resultado.nulos, nombre
    hecho = spark.read.format("delta").load("/opt/six/data/gold/fact_ronda_equipo")
    composiciones = spark.read.format("delta").load("/opt/six/data/gold/fact_composicion_ronda")
    operadores = spark.read.format("delta").load("/opt/six/data/gold/mart_operadores")
    cobertura = spark.read.format("delta").load("/opt/six/data/gold/mart_cobertura_calidad")
    hecho.createOrReplaceTempView("v_hecho")
    composiciones.createOrReplaceTempView("v_composiciones")
    operadores.createOrReplaceTempView("v_operadores")
    cobertura.createOrReplaceTempView("v_cobertura")
    resumen = spark.sql(f"""SELECT
      (SELECT count(*) FROM v_hecho WHERE sha256_rec='{HASH_R02}' AND resultado_valido IS NULL) r02_desconocidos,
      (SELECT count(*) FROM v_hecho WHERE NOT apto_resultados AND resultado_valido IS NOT NULL) resultados_invalidos,
      (SELECT count(*) FROM v_composiciones) composiciones,
      (SELECT count(*) FROM v_composiciones WHERE size(operadores)<>5 OR size(array_distinct(operadores))<>5 OR operadores<>sort_array(operadores) OR resultado_valido IS NULL) composiciones_invalidas,
      (SELECT count(*) FROM v_operadores WHERE win_rate < 0 OR win_rate > 1 OR pick_rate < 0 OR pick_rate > 1 OR (observaciones_validas=0 AND win_rate IS NOT NULL) OR (observaciones_validas>0 AND abs(win_rate-victorias*1.0/observaciones_validas)>0.000000001) OR (oportunidades>0 AND abs(pick_rate-coalesce(selecciones,0)*1.0/oportunidades)>0.000000001)) metricas_invalidas,
      (SELECT sum(rondas) FROM v_cobertura) rondas,
      (SELECT sum(aptas_resultados) FROM v_cobertura) aptas_resultados,
      (SELECT sum(aptas_composiciones) FROM v_cobertura) aptas_composiciones,
      (SELECT sum(aptas_mapa_zona) FROM v_cobertura) aptas_mapa_zona,
      (SELECT sum(incidencias) FROM v_cobertura) incidencias""").first()
    print("GOLD_REGLAS", resumen, flush=True)
    assert resumen.r02_desconocidos == 2 and resumen.resultados_invalidos == 0
    assert resumen.composiciones == 2 and resumen.composiciones_invalidas == 0 and resumen.metricas_invalidas == 0
    assert (resumen.rondas, resumen.aptas_resultados, resumen.aptas_composiciones, resumen.aptas_mapa_zona, resumen.incidencias) == (2, 1, 1, 1, 4)
    print("VALIDACION_GOLD_D07_CORRECTA", flush=True)
finally:
    spark.stop()
