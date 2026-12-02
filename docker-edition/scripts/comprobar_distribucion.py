"""Acreditación de hosts de tareas y registro de workers, sin escrituras Delta."""
import json
import urllib.request
from pyspark.sql import SparkSession

def localizar(filas: object) -> object:
    import socket
    import time
    time.sleep(2)
    yield (socket.gethostname(), socket.gethostbyname(socket.gethostname()), sum(1 for _ in filas))

spark = SparkSession.builder.appName("distribucion-fisica-d051").getOrCreate()
spark.sparkContext.setLogLevel("WARN")
try:
    assert spark.sparkContext.master == "spark://master:7077"
    with urllib.request.urlopen("http://master:8080/json", timeout=10) as respuesta:
        estado = json.load(respuesta)
    vivos = [w for w in estado["workers"] if w["state"] == "ALIVE"]
    print("Workers vivos:", vivos)
    assert len(vivos) >= 2, "No hay dos workers registrados"
    tareas = spark.sparkContext.parallelize(range(24), 12).mapPartitions(localizar).collect()
    print("Hosts físicos de tareas:", tareas)
    assert len({fila[0] for fila in tareas}) >= 2, "No se observaron tareas en dos hosts distintos"
    print("DISTRIBUCION_D051_CORRECTA")
finally:
    spark.stop()
