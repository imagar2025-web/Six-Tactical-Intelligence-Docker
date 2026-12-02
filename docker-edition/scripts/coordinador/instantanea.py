"""Exporta exclusivamente versiones Delta fijadas por el coordinador."""
import json
import sys
from pathlib import Path
from pyspark.sql import SparkSession

base = Path('/opt/six/data')
peticion = json.loads(Path(sys.argv[1]).read_text())
salida = Path(sys.argv[2])
salida.mkdir(parents=True, exist_ok=True)
spark = SparkSession.builder.appName('six-instantanea-d08').getOrCreate()
try:
    for nombre, version in peticion.items():
        tabla = spark.read.format('delta').option('versionAsOf', version).load(str(base / nombre))
        destino = salida / nombre.replace('/', '_')
        destino.with_suffix('.schema.json').write_text(tabla.schema.json())
        with destino.with_suffix('.jsonl').open('w') as archivo:
            for fila in tabla.toJSON().toLocalIterator():
                archivo.write(fila + '\n')
finally:
    spark.stop()
