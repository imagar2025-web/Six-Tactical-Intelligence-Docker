"""Driver continuo Bronze y reconciliación periódica coordinada."""
import fcntl
import logging
import os
import signal
import threading
import time
from pathlib import Path
from pyspark.sql import SparkSession, functions as F
from contrato import COLUMNAS_EVENTO, validar_particion
from persistencia import PersistenciaBronze


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    base = Path("/opt/six/data")
    (base / "bronze").mkdir(parents=True, exist_ok=True)
    (base / "landing/json").mkdir(parents=True, exist_ok=True)
    intervalo = float(os.environ.get("INTERVALO_RECONCILIACION", "15"))
    if intervalo <= 0:
        raise ValueError("Intervalo de reconciliación inválido")
    parar = threading.Event()
    signal.signal(signal.SIGTERM, lambda *_: parar.set())
    signal.signal(signal.SIGINT, lambda *_: parar.set())
    with (base / "bronze/.escritor.lock").open("a") as bloqueo:
        fcntl.flock(bloqueo, fcntl.LOCK_EX | fcntl.LOCK_NB)
        spark = SparkSession.builder.appName("six-bronze-continuo").getOrCreate()
        spark.sparkContext.setLogLevel("WARN")
        logging.getLogger("py4j").setLevel(logging.WARNING)
        consulta = None
        try:
            if spark.sparkContext.master != "spark://master:7077":
                raise ValueError("Bronze requiere el master Standalone aprobado")
            persistencia = PersistenciaBronze(spark, base)
            mutex = threading.Lock()
            def procesar(lote: object, numero: int) -> None:
                inicio = time.monotonic()
                with mutex:
                    validados = spark.createDataFrame(lote.rdd.mapPartitions(validar_particion), COLUMNAS_EVENTO).persist()
                    try:
                        logging.info("Microbatch %s: entradas=%s validados=%s", numero, lote.count(), validados.count())
                        persistencia.aplicar(validados, str(numero))
                    except Exception:
                        logging.exception("Microbatch %s fallido; conservar fuente y checkpoint", numero)
                        raise
                    finally:
                        validados.unpersist()
                logging.info("Microbatch %s: duracion_segundos=%.3f", numero, time.monotonic() - inicio)
            persistencia.aplicar(None, "inicial")
            ultimo_progreso = None
            entrada = spark.readStream.schema("value string").option("pathGlobFilter", "*.json").option("recursiveFileLookup", "true").text(str(base / "landing/json")).select("value", F.input_file_name().alias("archivo"))
            consulta = entrada.writeStream.foreachBatch(procesar).trigger(processingTime="5 seconds").option("checkpointLocation", str(base / "checkpoints/bronze")).start()
            proxima = time.monotonic() + intervalo
            while not parar.is_set():
                if consulta.awaitTermination(1):
                    break
                if time.monotonic() >= proxima:
                    with mutex:
                        if consulta.exception() is not None:
                            raise RuntimeError(str(consulta.exception()))
                        persistencia.aplicar(None, "reconciliacion")
                    proxima = time.monotonic() + intervalo
                progreso = consulta.lastProgress
                if progreso and progreso != ultimo_progreso:
                    logging.info("Progreso Spark: %s", progreso)
                    ultimo_progreso = progreso
        finally:
            if consulta is not None:
                consulta.stop()
            spark.stop()


if __name__ == "__main__":
    main()
