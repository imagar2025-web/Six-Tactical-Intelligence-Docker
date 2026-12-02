"""Pruebas del contrato y de la publicación de eventos."""
import hashlib
import json
import sys
import tempfile
import types
import unittest
from pathlib import Path

if sys.platform == "win32":
    sys.modules["fcntl"] = types.ModuleType("fcntl")
raiz = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(raiz / "R6-Tactical-Intelligence"))
sys.path.insert(0, str(raiz / "docker-edition" / "ingestion"))
from src.ingestion.models.registro_manifiesto import RegistroManifiesto
from servicio import COMMIT, publicar_evento

HASH_PARSER = "b" * 64


class PruebaPublicacion(unittest.TestCase):
    def setUp(self) -> None:
        self.temporal = tempfile.TemporaryDirectory()
        base = Path(self.temporal.name)
        self.salida = base / "ingesta"
        self.eventos = base / "eventos"
        (self.salida / "raw").mkdir(parents=True)
        self.hash_rec = "a" * 64
        self.contenido = '{"texto":"línea\\nñ"}\n'.encode("utf-8")
        (self.salida / "raw" / f"{self.hash_rec}.json").write_bytes(self.contenido)
        self.registro = RegistroManifiesto(self.hash_rec, "ronda.rec", f"raw/{self.hash_rec}.json", hashlib.sha256(self.contenido).hexdigest(), "PROCESADO", "2026-12-01T00:00:00+00:00", COMMIT, HASH_PARSER)

    def tearDown(self) -> None:
        self.temporal.cleanup()

    def test_evento_repetido_y_contrato(self) -> None:
        publicar_evento(self.registro, self.salida, self.eventos, HASH_PARSER)
        publicar_evento(self.registro, self.salida, self.eventos, HASH_PARSER)
        archivos = list(self.eventos.iterdir())
        self.assertEqual(len(archivos), 1)
        contenido = archivos[0].read_bytes()
        self.assertEqual(contenido.count(b"\n"), 1)
        evento = json.loads(contenido)
        self.assertEqual(evento["version_contrato"], 1)
        self.assertEqual(hashlib.sha256(evento["json_original"].encode("utf-8")).hexdigest(), self.registro.sha256_json)
        self.assertEqual(evento["ruta_rec"], "ronda.rec")

    def test_no_sobrescribe_conflicto(self) -> None:
        self.eventos.mkdir()
        destino = self.eventos / f"{self.hash_rec}.json"
        destino.write_bytes(b"conflicto")
        with self.assertRaises(ValueError):
            publicar_evento(self.registro, self.salida, self.eventos, HASH_PARSER)
        self.assertEqual(destino.read_bytes(), b"conflicto")

    def test_rechaza_crudo_alterado(self) -> None:
        (self.salida / "raw" / f"{self.hash_rec}.json").write_bytes(b"{}")
        with self.assertRaises(ValueError):
            publicar_evento(self.registro, self.salida, self.eventos, HASH_PARSER)
        self.assertFalse(self.eventos.exists())

    def test_rechaza_hash_de_parser_distinto(self) -> None:
        with self.assertRaises(ValueError):
            publicar_evento(self.registro, self.salida, self.eventos, "c" * 64)
        self.assertFalse(self.eventos.exists())

    def test_reconstruye_evento_ausente(self) -> None:
        publicar_evento(self.registro, self.salida, self.eventos, HASH_PARSER)
        evento = self.eventos / f"{self.hash_rec}.json"
        esperado = evento.read_bytes()
        evento.unlink()
        publicar_evento(self.registro, self.salida, self.eventos, HASH_PARSER)
        self.assertEqual(evento.read_bytes(), esperado)


if __name__ == "__main__":
    unittest.main()
