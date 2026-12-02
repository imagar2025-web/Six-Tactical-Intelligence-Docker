"""Servicio residente de ingesta y publicación de eventos acreditados."""
import fcntl
import hashlib
import json
import logging
import os
import signal
import tempfile
import threading
from dataclasses import asdict
from pathlib import Path

from src.ingestion.manifest import ManifiestoIngesta
from politica import PoliticaIngesta

COMMIT = "dec19fa786a4591b63cb44e12891a51461915557"
RUTA_METADATOS = Path("/opt/six/bin/metadatos.json")
DATOS = Path("/opt/six/data")


def publicar_evento(registro: object, salida: Path, destino: Path, hash_parser: str) -> None:
    """Publica un evento sin reemplazar un archivo existente incompatible."""
    datos = asdict(registro)
    if datos["estado"] != "PROCESADO":
        return
    if datos["commit_parser"] != COMMIT or datos["sha256_parser"] != hash_parser:
        raise ValueError("La procedencia del parser no coincide")
    if datos["ruta_json"] != f"raw/{datos['sha256_rec']}.json":
        raise ValueError("Ruta de JSON crudo incompatible")
    crudo = salida / datos["ruta_json"]
    if crudo.is_symlink() or not crudo.is_file():
        raise ValueError("JSON crudo ausente o no regular")
    contenido = crudo.read_bytes()
    if hashlib.sha256(contenido).hexdigest() != datos["sha256_json"]:
        raise ValueError("Hash del JSON crudo incompatible")
    texto = contenido.decode("utf-8")
    json.loads(texto)
    evento = {"version_contrato": 1, **{clave: datos[clave] for clave in (
        "sha256_rec", "sha256_json", "ruta_rec", "ruta_json", "fecha_utc",
        "commit_parser", "sha256_parser", "estado")}, "json_original": texto}
    serializado = (json.dumps(evento, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")
    destino.mkdir(parents=True, exist_ok=True)
    final = destino / f"{datos['sha256_rec']}.json"
    temporales = salida / "temporales_eventos"
    temporales.mkdir(parents=True, exist_ok=True)
    temporal = None
    try:
        with tempfile.NamedTemporaryFile(dir=temporales, prefix="evento-", delete=False) as archivo:
            temporal = Path(archivo.name)
            archivo.write(serializado)
            archivo.flush()
            os.fsync(archivo.fileno())
        try:
            os.link(temporal, final)
            logging.info("Evento publicado: %s", final.name)
        except FileExistsError:
            if final.is_symlink() or not final.is_file() or final.read_bytes() != serializado:
                raise ValueError(f"Evento existente incompatible: {final}")
    finally:
        if temporal is not None:
            temporal.unlink(missing_ok=True)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    intervalo = float(os.environ.get("INTERVALO_SONDEO", "5"))
    espera_error = float(os.environ.get("ESPERA_ERROR", "60"))
    if intervalo <= 0 or espera_error <= 0:
        raise ValueError("Los intervalos deben ser positivos")
    entrada = DATOS / "landing/rec"
    salida = DATOS / "ingesta"
    eventos = DATOS / "landing/json"
    parser = Path("/opt/six/bin/r6-dissect")
    entrada.mkdir(parents=True, exist_ok=True)
    salida.mkdir(parents=True, exist_ok=True)
    detener = threading.Event()
    def solicitar_parada(signum: int, frame: object) -> None:
        logging.info("Parada solicitada; se terminará el ciclo actual")
        detener.set()
    signal.signal(signal.SIGTERM, solicitar_parada)
    signal.signal(signal.SIGINT, solicitar_parada)
    with (salida / ".ingestion.lock").open("a") as bloqueo:
        try:
            fcntl.flock(bloqueo, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise RuntimeError("Ya existe un escritor de ingesta") from error
        metadatos = json.loads(RUTA_METADATOS.read_text(encoding="utf-8"))
        hash_parser = metadatos.get("sha256_parser")
        if metadatos.get("commit_parser") != COMMIT or not isinstance(hash_parser, str):
            raise ValueError("Metadatos de compilación incompatibles")
        if not os.access(parser, os.X_OK) or hashlib.sha256(parser.read_bytes()).hexdigest() != hash_parser:
            raise ValueError("Parser ausente, sin permiso de ejecución o hash incompatible")
        cabecera = parser.read_bytes()[:20]
        if cabecera[:6] != b"\x7fELF\x02\x01" or cabecera[18:20] != b"\x3e\x00":
            raise ValueError("El parser debe ser un ELF Linux x86-64")
        politica = PoliticaIngesta(entrada, salida, DATOS / "quarantine", parser, COMMIT, int(os.environ.get("MAX_INTENTOS", "3")), int(espera_error))
        logging.info("Servicio de ingesta iniciado")
        while not detener.is_set():
            try:
                politica.ejecutar()
                manifiesto = ManifiestoIngesta(salida / "manifiesto.json")
                for registro in manifiesto.registros.values():
                    try:
                        publicar_evento(registro, salida, eventos, hash_parser)
                    except (OSError, ValueError, UnicodeError) as error:
                        logging.error("Evento %s: %s", registro.sha256_rec, error)
            except (OSError, ValueError) as error:
                logging.exception("Error de ciclo: %s", error)
            detener.wait(intervalo)
        logging.info("Servicio de ingesta detenido")


if __name__ == "__main__":
    main()

