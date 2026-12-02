"""Prueba sintética aislada de snapshots tras checkpoint Parquet Delta."""
import argparse
import json
from pathlib import Path
from pyspark.sql import SparkSession

argumentos = argparse.ArgumentParser()
argumentos.add_argument("--leer", action="store_true")
opciones = argumentos.parse_args()
spark = SparkSession.builder.appName("compatibilidad-d051").getOrCreate()
spark.sparkContext.setLogLevel("WARN")
try:
    assert spark.version == "4.1.0", spark.version
    assert spark.sparkContext.master == "spark://master:7077"
    print("Spark:", spark.version, "Scala:", spark.sparkContext._jvm.scala.util.Properties.versionNumberString())
    print("Java:", spark.sparkContext._jvm.java.lang.System.getProperty("java.version"))
    ruta = Path("/opt/six/data/validacion/d051_checkpoint")
    if not opciones.leer:
        if ruta.exists():
            raise ValueError("La tabla de prueba ya existe; conservarla y usar un proyecto nuevo")
        spark.sql(f"CREATE TABLE delta.`{ruta}` (id BIGINT) USING DELTA TBLPROPERTIES ('delta.checkpointInterval'='10', 'delta.checkpointPolicy'='classic')")
        for numero in range(15):
            spark.sql(f"INSERT INTO delta.`{ruta}` VALUES ({numero})")
            assert spark.read.format("delta").load(str(ruta)).count() == numero + 1
    archivos = list((ruta / "_delta_log").glob("*.checkpoint*.parquet"))
    assert archivos, "No existe checkpoint Parquet"
    ultimo = json.loads((ruta / "_delta_log/_last_checkpoint").read_text())
    assert ultimo["version"] >= 10, ultimo
    # Lectura física y reconstrucción del snapshot por Delta.
    for archivo in archivos:
        assert spark.read.parquet(str(archivo)).count() > 0
    assert [r.id for r in spark.read.format("delta").load(str(ruta)).orderBy("id").collect()] == list(range(15))
    spark.sql(f"DESCRIBE HISTORY delta.`{ruta}`").select("version", "operation").show(20, False)
    print("CHECKPOINT_PARQUET_D051_CORRECTO", "sesion_nueva" if opciones.leer else "creacion", ultimo)
finally:
    spark.stop()
