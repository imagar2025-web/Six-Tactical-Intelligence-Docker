"""Pruebas sintéticas del contrato Bronze, sin Spark."""
import hashlib
import json
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "streaming"))
from contrato import validar_evento


class PruebaContratoBronze(unittest.TestCase):
    def datos(self) -> dict:
        texto = '{"texto":"ñ\\n"}'
        return dict(version_contrato=1, sha256_rec="a"*64, sha256_json=hashlib.sha256(texto.encode()).hexdigest(), ruta_rec="r01.rec", ruta_json="raw/"+"a"*64+".json", fecha_utc="2026-12-01T00:00:00+00:00", commit_parser="b"*40, sha256_parser="c"*64, estado="PROCESADO", json_original=texto)
    def test_valido_conserva_texto(self) -> None:
        datos = self.datos()
        self.assertEqual(validar_evento(json.dumps(datos), "file:///landing/"+"a"*64+".json"), datos)
    def test_rechaza_hash_y_version(self) -> None:
        for campo, valor in (("sha256_json", "0"*64), ("version_contrato", True), ("ruta_rec", "../origen")):
            datos = self.datos(); datos[campo] = valor
            with self.assertRaises((ValueError, TypeError)):
                validar_evento(json.dumps(datos), "file:///"+"a"*64+".json")
    def test_rechaza_claves_duplicadas(self) -> None:
        texto = json.dumps(self.datos())[:-1] + ',"estado":"PROCESADO"}'
        with self.assertRaises(ValueError):
            validar_evento(texto, "file:///"+"a"*64+".json")
    def test_rechaza_nombre_y_campos(self) -> None:
        with self.assertRaises(ValueError):
            validar_evento(json.dumps(self.datos()), "file:///otro.json")
        datos=self.datos(); datos["ajeno"]=1
        with self.assertRaises(ValueError):
            validar_evento(json.dumps(datos), "file:///"+"a"*64+".json")
