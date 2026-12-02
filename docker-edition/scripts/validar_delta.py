"""Comprueba conectividad, Delta e idempotencia sobre una tabla de prueba persistente."""
import argparse
import platform
from pyspark.sql import SparkSession

argumentos = argparse.ArgumentParser()
argumentos.add_argument("--leer", action="store_true")
opciones = argumentos.parse_args()
spark = SparkSession.builder.appName("validacion-d03").getOrCreate()
print("Spark:", spark.version, "Python:", platform.python_version())
print("Java:", spark.sparkContext._jvm.java.lang.System.getProperty("java.version"))
print("Scala:", spark.sparkContext._jvm.scala.util.Properties.versionNumberString())
print("Master:", spark.sparkContext.master)
assert spark.sparkContext.master == "spark://master:7077"
assert spark.version == "4.1.0"
assert platform.python_version() == "3.10.12"
assert spark.sparkContext._jvm.scala.util.Properties.versionNumberString() == "2.13.17"
assert spark.sparkContext._jvm.java.lang.System.getProperty("java.version").startswith("17.")
assert spark.range(0, 100, 1, 4).repartition(4).count() == 100
executores = spark.sparkContext._jsc.sc().getExecutorMemoryStatus().size() - 1
print("Executores conectados:", executores)
assert executores >= 1
ruta = "/opt/six/data/validacion/delta_d03"
if not opciones.leer:
    spark.range(0, 3).write.format("delta").mode("overwrite").save(ruta)
    consulta = f"""MERGE INTO delta.`{ruta}` destino
        USING (SELECT 2L AS id UNION ALL SELECT 3L AS id) origen
        ON destino.id = origen.id WHEN NOT MATCHED THEN INSERT *"""
    spark.sql(consulta)
    spark.sql(consulta)
valores = [fila.id for fila in spark.read.format("delta").load(ruta).orderBy("id").collect()]
assert valores == [0, 1, 2, 3], valores
spark.sql(f"DESCRIBE HISTORY delta.`{ruta}`").select("version", "operation").show(truncate=False)
print("VALIDACION_D03_CORRECTA:", valores)
spark.stop()

