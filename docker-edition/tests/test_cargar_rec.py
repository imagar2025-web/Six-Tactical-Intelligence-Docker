"""Pruebas de publicación del REC y limpieza de temporales."""
import hashlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ingestion"))
from cargar_rec import publicar


class PruebaCarga(unittest.TestCase):
    def test_limpia_temporal_en_exito_y_error(self) -> None:
        with tempfile.TemporaryDirectory() as carpeta:
            entrada = Path(carpeta) / "entrada"
            temporales = Path(carpeta) / "temporales"
            datos = b"contenido"
            resumen = hashlib.sha256(datos).hexdigest()
            publicar(io.BytesIO(datos), "ronda.rec", resumen, entrada, temporales)
            self.assertEqual((entrada / "ronda.rec").read_bytes(), datos)
            self.assertEqual(list(temporales.iterdir()), [])
            with self.assertRaises(ValueError):
                publicar(io.BytesIO(datos), "otro.rec", "0" * 64, entrada, temporales)
            self.assertFalse((entrada / "otro.rec").exists())
            self.assertEqual(list(temporales.iterdir()), [])
            with self.assertRaises(FileExistsError):
                publicar(io.BytesIO(datos), "ronda.rec", resumen, entrada, temporales)
            self.assertEqual((entrada / "ronda.rec").read_bytes(), datos)
            self.assertEqual(list(temporales.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
