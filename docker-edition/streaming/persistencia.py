"""Validaciones y MERGE por ruta, con semántica académica Bronze."""
import logging
import hashlib
import time
import os
from pathlib import Path
from pyspark.sql import functions as F
from contrato import COLUMNAS_RAW, COLUMNAS_CONTROL
from manifiesto import leer_manifiesto
from reconciliacion import ControlReconciliacion


class PersistenciaBronze:
    def __init__(self, spark: object, base: Path) -> None:
        self.spark = spark
        self.base = base
        self.reconciliacion = ControlReconciliacion()
        self.raw = str(base / "bronze/replays_raw")
        self.control = str(base / "bronze/manifiesto_ingesta")
        for ruta, esquema in ((self.raw, COLUMNAS_RAW), (self.control, COLUMNAS_CONTROL)):
            if not (Path(ruta) / "_delta_log").is_dir():
                spark.createDataFrame([], esquema).write.format("delta").mode("errorifexists").save(ruta)
            if spark.read.format("delta").load(ruta).schema != spark.createDataFrame([], esquema).schema:
                raise ValueError(f"Esquema de destino incompatible: {ruta}")

    def comprobar(self, entrada: object, destino: object, campos: list[str], control: bool = False) -> None:
        iguales = F.lit(True)
        for campo in campos:
            iguales = iguales & F.col(f"e.{campo}").eqNullSafe(F.col(f"d.{campo}"))
        if control:
            transicion = (F.col("d.estado_extraccion") == "ERROR") & F.col("e.estado_extraccion").isin("ERROR", "PROCESADO")
            for campo in ("ruta_rec", "commit_parser", "sha256_parser"):
                transicion = transicion & F.col(f"e.{campo}").eqNullSafe(F.col(f"d.{campo}"))
            iguales = iguales | transicion
        if entrada.alias("e").join(destino.alias("d"), "sha256_rec").where(~iguales).limit(1).count():
            raise ValueError("Conflicto de contenido o procedencia; se conserva el destino")

    def aplicar(self, eventos: object | None, lote: str) -> None:
        inicio = time.monotonic()
        ruta_manifiesto = self.base / "ingesta/manifiesto.json"
        contenido = ruta_manifiesto.read_bytes() if ruta_manifiesto.exists() else None
        firma = (hashlib.sha256(contenido or b"").hexdigest(), self.version_raw())
        if eventos is None and not self.reconciliacion.necesaria(firma):
            logging.info("Reconciliación omitida: sin cambios; pendientes=%s", self.reconciliacion.pendientes)
            return
        raw_destino = self.spark.read.format("delta").load(self.raw)
        control_destino = self.spark.read.format("delta").load(self.control)
        registros = leer_manifiesto(ruta_manifiesto, contenido)
        for destino in (raw_destino, control_destino):
            if destino.where("sha256_rec IS NULL").limit(1).count() or destino.groupBy("sha256_rec").count().where("count > 1").limit(1).count():
                raise ValueError("Claves duplicadas o nulas en destino")
        columnas = [campo.split()[0] for campo in COLUMNAS_CONTROL.split(", ")]
        filas = [(r["sha256_rec"], r["sha256_json"], r["ruta_rec"], r["ruta_json"], r["commit_parser"], r["sha256_parser"], r["fecha_utc"], r["estado"], r["error"]) for r in registros]
        manifiesto = self.spark.createDataFrame(filas, COLUMNAS_CONTROL)
        if control_destino.select("sha256_rec").join(manifiesto.select("sha256_rec"), "sha256_rec", "left_anti").limit(1).count():
            raise ValueError("El manifiesto D04 perdió claves ya acreditadas")
        nuevos = self.spark.createDataFrame([], COLUMNAS_RAW)
        if eventos is not None:
            recibidos = eventos.count()
            eventos = eventos.dropDuplicates()
            logging.info("Lote %s: validados=%s duplicados_internos=%s", lote, recibidos, recibidos - eventos.count())
            if eventos.groupBy("sha256_rec").count().where("count > 1").limit(1).count():
                raise ValueError("Conflictos dentro del microbatch")
            nuevos = eventos.select("sha256_rec", "sha256_json", "ruta_rec", "ruta_json", "commit_parser", "sha256_parser", F.col("fecha_utc").alias("fecha_extraccion"), F.current_timestamp().alias("fecha_ingesta"), "json_original")
            claves = eventos.select("sha256_rec")
            if claves.join(manifiesto.where("estado_extraccion = 'PROCESADO'"), "sha256_rec", "left_anti").limit(1).count():
                raise ValueError("Evento no acreditado en el manifiesto D04")
            self.comprobar(nuevos, raw_destino, [c for c in nuevos.columns if c not in ("sha256_rec", "fecha_ingesta")])
        acreditados = raw_destino.unionByName(nuevos).dropDuplicates(["sha256_rec"])
        control = manifiesto.where("estado_extraccion = 'ERROR'").unionByName(manifiesto.where("estado_extraccion = 'PROCESADO'").join(acreditados.select("sha256_rec"), "sha256_rec", "left_semi"))
        campos = ["sha256_json", "ruta_rec", "ruta_json", "commit_parser", "sha256_parser", "fecha_extraccion"]
        # Ningún ERROR puede degradar un JSON ya acreditado.
        if manifiesto.where("estado_extraccion = 'ERROR'").join(acreditados, "sha256_rec").limit(1).count():
            raise ValueError("Regresión de PROCESADO a ERROR")
        self.comprobar(control.where("estado_extraccion = 'PROCESADO'"), acreditados, campos)
        self.comprobar(nuevos, raw_destino, [c for c in nuevos.columns if c not in ("sha256_rec", "fecha_ingesta")])
        self.comprobar(control, control_destino, [c for c in columnas if c != "sha256_rec"], True)
        raw_insertar = nuevos.join(raw_destino.select("sha256_rec"), "sha256_rec", "left_anti")
        control_insertar = control.join(control_destino.select("sha256_rec"), "sha256_rec", "left_anti")
        iguales = F.lit(True)
        for campo in columnas:
            iguales = iguales & F.col(f"e.{campo}").eqNullSafe(F.col(f"d.{campo}"))
        control_actualizar = control.alias("e").join(control_destino.alias("d"), "sha256_rec").where(~iguales).select("e.*")
        cambios = control_insertar.unionByName(control_actualizar).persist()
        try:
            inserciones_raw = raw_insertar.count()
            inserciones_control = control_insertar.count()
            actualizaciones = control_actualizar.count()
            logging.info("Lote %s: inserciones_raw_previstas=%s inserciones_control_previstas=%s actualizaciones_control_previstas=%s duplicados_destino=%s", lote, inserciones_raw, inserciones_control, actualizaciones, nuevos.count() - inserciones_raw)
            if inserciones_raw:
                raw_insertar.createOrReplaceTempView("entrada_raw_d05")
                self.spark.sql(f"MERGE INTO delta.`{self.raw}` d USING entrada_raw_d05 e ON d.sha256_rec=e.sha256_rec WHEN NOT MATCHED THEN INSERT *")
                self.metricas(self.raw, lote)
            if eventos is not None and os.environ.get("FALLO_ENTRE_MERGE") == "1":
                marcador = self.base / "bronze/.fallo_d05"
                if not marcador.exists():
                    marcador.write_text("Fallo sintético de prueba\n", encoding="utf-8")
                    raise RuntimeError("Fallo sintético entre MERGE")
            if inserciones_control or actualizaciones:
                cambios.createOrReplaceTempView("entrada_control_d05")
                self.spark.sql(f"MERGE INTO delta.`{self.control}` d USING entrada_control_d05 e ON d.sha256_rec=e.sha256_rec WHEN MATCHED AND d.estado_extraccion='ERROR' THEN UPDATE SET * WHEN NOT MATCHED THEN INSERT *")
                self.metricas(self.control, lote)
            pendientes = manifiesto.where("estado_extraccion = 'PROCESADO'").join(acreditados.select("sha256_rec"), "sha256_rec", "left_anti").limit(1).count() > 0
            self.reconciliacion.confirmar((firma[0], self.version_raw()), pendientes)
            logging.info("Lote %s completado: pendientes=%s duracion=%.3f", lote, pendientes, time.monotonic() - inicio)
        finally:
            cambios.unpersist()

    def version_raw(self) -> str:
        # Volumen local y escritor único: un commit raw invalida la caché.
        return max((p.name for p in (Path(self.raw) / "_delta_log").glob("[0-9]*.json")), default="")

    def metricas(self, ruta: str, lote: str) -> None:
        logging.info("Lote %s: métricas Delta %s %s", lote, ruta, self.spark.sql(f"DESCRIBE HISTORY delta.`{ruta}`").select("version", "operationMetrics").first())
