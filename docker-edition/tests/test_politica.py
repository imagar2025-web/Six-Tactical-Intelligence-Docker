"""Pruebas acotadas de la política persistente de reintentos."""
import hashlib
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace

raiz = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(raiz / "R6-Tactical-Intelligence"))
sys.path.insert(0, str(raiz / "docker-edition" / "ingestion"))
from politica import PoliticaIngesta
from src.ingestion.models.archivo_replay import ArchivoReplay
from src.ingestion.models.replay_con_hash import ReplayConHash
from datetime import datetime, timezone


class PruebaPolitica(unittest.TestCase):
    def setUp(self) -> None:
        self.temporal = tempfile.TemporaryDirectory()
        base = Path(self.temporal.name)
        self.entrada = base / "rec"
        self.salida = base / "ingesta"
        self.cuarentena = base / "quarantine"
        self.entrada.mkdir()
        self.salida.mkdir()
        self.parser = base / "parser"
        self.parser.write_bytes(b"parser")

    def tearDown(self) -> None:
        self.temporal.cleanup()

    def politica(self) -> PoliticaIngesta:
        return PoliticaIngesta(self.entrada, self.salida, self.cuarentena, self.parser, "commit", maximos=2, espera=1)

    def test_reintentos_persisten_y_cuarentena_conserva_original(self) -> None:
        original = self.entrada / "invalido.rec"
        original.write_bytes(b"invalido")
        hash_rec = hashlib.sha256(original.read_bytes()).hexdigest()
        with patch("politica.MotorIngesta", side_effect=ValueError("fallo no clasificado")):
            politica = self.politica()
            politica.ejecutar()
            self.assertEqual(politica.estado["registros"][hash_rec]["intentos"], 1)
            politica = self.politica()
            politica.ejecutar()
            self.assertEqual(politica.estado["registros"][hash_rec]["intentos"], 1)
            politica.estado["registros"][hash_rec]["proximo_intento"] = 0
            politica._guardar()
            politica = self.politica()
            politica.ejecutar()
            self.assertEqual(politica.estado["registros"][hash_rec]["estado"], "RECHAZADO")
            self.assertEqual(politica.estado["registros"][hash_rec]["clasificacion"], "INTENTOS_AGOTADOS_CAUSA_NO_CONFIRMADA")
            self.assertEqual((self.cuarentena / f"{hash_rec}.rec").read_bytes(), b"invalido")
            self.assertEqual(original.read_bytes(), b"invalido")
            politica.ejecutar()
            self.assertEqual(politica.estado["registros"][hash_rec]["intentos"], 2)

    def test_valido_se_procesa_durante_espera_de_error(self) -> None:
        malo = self.entrada / "a.rec"
        malo.write_bytes(b"incorrecto")
        valido = self.entrada / "b.rec"
        valido.write_bytes(b"valido")
        hash_valido = hashlib.sha256(b"valido").hexdigest()
        class MotorSimulado:
            def __init__(self, entrada: Path, salida: Path, parser: Path, commit: str) -> None:
                self.nombre = next(entrada.rglob("*.rec")).name
                self.manifiesto = SimpleNamespace(registros={hash_valido: SimpleNamespace(estado="PROCESADO")})
            def ejecutar(self) -> dict:
                if self.nombre == "a.rec":
                    return {"errores": ["parser"], "conflictos": []}
                return {"errores": [], "conflictos": []}
        with patch("politica.MotorIngesta", MotorSimulado):
            politica = self.politica()
            politica.ejecutar()
            hash_malo = hashlib.sha256(b"incorrecto").hexdigest()
            self.assertEqual(politica.estado["registros"][hash_malo]["estado"], "ESPERA")
            self.assertNotIn(hash_valido, politica.estado["registros"])
            self.assertEqual(valido.read_bytes(), b"valido")
    def test_rec_vacio_se_cuarentena_y_un_segundo_se_intenta(self) -> None:
        (self.entrada / "vacio.rec").write_bytes(b"")
        (self.entrada / "nuevo.rec").write_bytes(b"nuevo")
        with patch("politica.MotorIngesta", side_effect=ValueError("error")) as motor:
            politica = self.politica()
            politica.ejecutar()
            self.assertEqual(motor.call_count, 2)
            hash_vacio = hashlib.sha256(b"").hexdigest()
            self.assertEqual(politica.estado["registros"][hash_vacio]["clasificacion"], "REC_VACIO")
            self.assertEqual((self.cuarentena / f"{hash_vacio}.rec").read_bytes(), b"")


if __name__ == "__main__":
    unittest.main()
