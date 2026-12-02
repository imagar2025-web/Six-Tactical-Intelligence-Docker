from pathlib import Path
from pyspark.sql import SparkSession, functions as F
from persistencia import PersistenciaBronze

spark = SparkSession.builder.appName('conflicto-raw-d051').getOrCreate()
spark.sparkContext.setLogLevel('ERROR')
try:
    persistencia = PersistenciaBronze(spark, Path('/opt/six/data/validacion/d051_bronze'))
    destino = spark.read.format('delta').load(persistencia.raw)
    assert destino.count() == 1
    entrada = destino.withColumn('ruta_rec', F.lit('ruta-distinta.rec'))
    campos = [c for c in entrada.columns if c not in ('sha256_rec', 'fecha_ingesta')]
    try:
        persistencia.comprobar(entrada, destino, campos)
    except ValueError as error:
        assert 'Conflicto de contenido o procedencia' in str(error)
        print('CONFLICTO_RAW_RECHAZADO')
    else:
        raise AssertionError('No se rechazó el contenido discordante')
finally:
    spark.stop()
