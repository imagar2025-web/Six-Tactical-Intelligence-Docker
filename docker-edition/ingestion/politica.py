"""Política de intentos por contenido para el motor batch existente."""
import hashlib
import json
import logging
import os
import shutil
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

from src.ingestion.deduplication import deduplicar_replays
from src.ingestion.discovery import descubrir_replays
from src.ingestion.engine import MotorIngesta
from src.ingestion.manifest import ManifiestoIngesta


def guardar_atomico(ruta: Path, datos: dict) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    temporal = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=ruta.parent, delete=False) as archivo:
            temporal = Path(archivo.name)
            json.dump(datos, archivo, ensure_ascii=False, sort_keys=True)
            archivo.write("\n")
            archivo.flush()
            os.fsync(archivo.fileno())
        os.replace(temporal, ruta)
    finally:
        if temporal is not None:
            temporal.unlink(missing_ok=True)


class PoliticaIngesta:
    """Coordina lotes individuales, reintentos persistentes y cuarentena."""
    def __init__(self, entrada: Path, salida: Path, cuarentena: Path, parser: Path, commit: str, maximos: int = 3, espera: int = 60) -> None:
        self.entrada = entrada
        self.salida = salida
        self.cuarentena = cuarentena
        self.parser = parser
        self.commit = commit
        self.maximos = maximos
        self.espera = espera
        if maximos < 1 or espera < 1:
            raise ValueError("El número de intentos y la espera deben ser positivos")
        self.ruta_estado = salida / "reintentos.json"
        self.estado = {"version": 1, "registros": {}}
        if self.ruta_estado.exists():
            self.estado = json.loads(self.ruta_estado.read_text(encoding="utf-8"))
            if set(self.estado) != {"version", "registros"} or self.estado["version"] != 1 or not isinstance(self.estado["registros"], dict):
                raise ValueError("Estado de reintentos inválido")

    def _guardar(self) -> None:
        guardar_atomico(self.ruta_estado, self.estado)

    def _cuarentena(self, replay: object, detalle: dict) -> None:
        """Copia verificada sin modificar el REC de origen ni reemplazar evidencia."""
        self.cuarentena.mkdir(parents=True, exist_ok=True)
        ruta = self.cuarentena / f"{replay.sha256}.rec"
        temporal = None
        try:
            with replay.replay.ruta_absoluta.open("rb") as origen, tempfile.NamedTemporaryFile(dir=self.cuarentena, delete=False) as archivo:
                temporal = Path(archivo.name)
                resumen = hashlib.sha256()
                for bloque in iter(lambda: origen.read(1024 * 1024), b""):
                    resumen.update(bloque)
                    archivo.write(bloque)
                archivo.flush()
                os.fsync(archivo.fileno())
            if resumen.hexdigest() != replay.sha256:
                raise ValueError("El REC cambió durante la copia de cuarentena")
            try:
                os.link(temporal, ruta)
            except FileExistsError:
                if ruta.is_symlink() or hashlib.sha256(ruta.read_bytes()).hexdigest() != replay.sha256:
                    raise ValueError("Conflicto en cuarentena")
        finally:
            if temporal is not None:
                temporal.unlink(missing_ok=True)
        metadatos = self.cuarentena / f"{replay.sha256}.json"
        evidencia = {"sha256_rec": replay.sha256, "ruta_rec": replay.replay.ruta_relativa.as_posix(), "motivo": detalle["motivo"], "fecha_utc": detalle["fecha_utc"], "clasificacion": detalle["clasificacion"]}
        contenido = (json.dumps(evidencia, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")
        temporal = None
        try:
            with tempfile.NamedTemporaryFile(dir=self.cuarentena, delete=False) as archivo:
                temporal = Path(archivo.name)
                archivo.write(contenido)
                archivo.flush()
                os.fsync(archivo.fileno())
            try:
                os.link(temporal, metadatos)
            except FileExistsError:
                if metadatos.is_symlink() or json.loads(metadatos.read_text(encoding="utf-8")).get("sha256_rec") != replay.sha256:
                    raise ValueError("Metadatos de cuarentena incompatibles")
        finally:
            if temporal is not None:
                temporal.unlink(missing_ok=True)

    def ejecutar(self) -> None:
        replays = deduplicar_replays(descubrir_replays(self.entrada))
        for incidencia in replays.incidencias:
            logging.error("Error de lectura: %s", incidencia)
        for replay in replays.unicos:
            detalle = self.estado["registros"].get(replay.sha256)
            if detalle:
                registro = ManifiestoIngesta(self.salida / "manifiesto.json").registros.get(replay.sha256)
                crudo = self.salida / "raw" / f"{replay.sha256}.json"
                if registro and registro.estado == "PROCESADO" and registro.commit_parser == self.commit and registro.sha256_parser == hashlib.sha256(self.parser.read_bytes()).hexdigest() and registro.ruta_json == f"raw/{replay.sha256}.json" and not crudo.is_symlink() and crudo.is_file() and hashlib.sha256(crudo.read_bytes()).hexdigest() == registro.sha256_json:
                    del self.estado["registros"][replay.sha256]
                    self._guardar()
                    continue
            if detalle and detalle["estado"] == "ESPERA" and detalle["intentos"] >= self.maximos:
                detalle["estado"] = "RECHAZADO"
                detalle["clasificacion"] = "INTENTOS_AGOTADOS_CAUSA_NO_CONFIRMADA"
                self._guardar()
            if detalle and detalle["estado"] == "RECHAZADO":
                try:
                    self._cuarentena(replay, detalle)
                except (OSError, ValueError) as error:
                    logging.error("Cuarentena pendiente %s: %s", replay.sha256, error)
                continue
            if detalle and detalle["estado"] == "ESPERA" and time.time() < detalle["proximo_intento"]:
                continue
            intentos = detalle["intentos"] if detalle else 0
            # Registrar antes de ejecutar evita reintentos ilimitados tras interrupciones.
            intento = {"estado": "ESPERA", "intentos": intentos + 1, "proximo_intento": time.time() + self.espera, "ruta_rec": replay.replay.ruta_relativa.as_posix(), "motivo": "Intento interrumpido o pendiente", "fecha_utc": datetime.now(timezone.utc).isoformat(), "clasificacion": "DESCONOCIDO"}
            self.estado["registros"][replay.sha256] = intento
            self._guardar()
            try:
                with tempfile.TemporaryDirectory(prefix="lote-", dir=self.salida) as carpeta:
                    raiz = Path(carpeta)
                    vinculo = raiz / replay.replay.ruta_relativa
                    vinculo.parent.mkdir(parents=True, exist_ok=True)
                    os.link(replay.replay.ruta_absoluta, vinculo)
                    motor = MotorIngesta(raiz, self.salida, self.parser, self.commit)
                    resumen = motor.ejecutar()
                    registro = motor.manifiesto.registros.get(replay.sha256)
                    if resumen["errores"] or resumen["conflictos"] or not registro or registro.estado != "PROCESADO":
                        raise ValueError("; ".join(resumen["errores"] + resumen["conflictos"]) or "No se acreditó la extracción")
                del self.estado["registros"][replay.sha256]
                self._guardar()
            except (OSError, ValueError) as error:
                intento["motivo"] = str(error)
                if replay.replay.tamano_bytes == 0:
                    intento["estado"] = "RECHAZADO"
                    intento["clasificacion"] = "REC_VACIO"
                elif intento["intentos"] >= self.maximos:
                    intento["estado"] = "RECHAZADO"
                    intento["clasificacion"] = "INTENTOS_AGOTADOS_CAUSA_NO_CONFIRMADA"
                self._guardar()
                logging.error("Ingesta %s: %s", replay.sha256, error)
                if intento["estado"] == "RECHAZADO":
                    try:
                        self._cuarentena(replay, intento)
                    except (OSError, ValueError) as error_cuarentena:
                        logging.error("Cuarentena pendiente %s: %s", replay.sha256, error_cuarentena)
