"""Pruebas del estado local de reconciliación, sin Spark."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "streaming"))
from reconciliacion import ControlReconciliacion

class PruebaReconciliacion(unittest.TestCase):
    def test_inicial_cambios_y_pendientes(self) -> None:
        control = ControlReconciliacion()
        firma = ("manifiesto", "10.json")
        self.assertTrue(control.necesaria(firma))
        control.confirmar(firma, True)
        self.assertFalse(control.necesaria(firma))
        self.assertTrue(control.pendientes)
        self.assertTrue(control.necesaria(("manifiesto", "11.json")))
        self.assertTrue(control.necesaria(("otro", "10.json")))
        control.confirmar(("otro", "11.json"), False)
        self.assertFalse(control.pendientes)
    def test_fallo_no_confirma(self) -> None:
        control = ControlReconciliacion()
        self.assertTrue(control.necesaria(("a", "1")))
        self.assertTrue(control.necesaria(("a", "1")))
