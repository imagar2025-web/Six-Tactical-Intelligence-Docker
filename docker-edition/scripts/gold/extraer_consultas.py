"""Extrae las consultas Gold del notebook de referencia sin modificarlo."""
import json
from pathlib import Path
import sys

notebook = Path(sys.argv[1])
destino = Path(sys.argv[2])
contenido = json.loads(notebook.read_text(encoding="utf-8"))
celdas = ["".join(celda["source"]) for celda in contenido["cells"] if celda["cell_type"] == "code"]
coincidencias = [celda for celda in celdas if "vistas = {" in celda and "mart_cobertura_calidad" in celda]
if len(coincidencias) != 1:
    raise ValueError("No se encontró la celda única de consultas Gold")
entorno = {"silver": "__SILVER__", "gold": "__GOLD__"}
exec(compile(coincidencias[0], str(notebook), "exec"), entorno)
consultas = entorno["vistas"]
if len(consultas) != 16:
    raise ValueError("El notebook no contiene 16 consultas")
destino.mkdir(parents=True, exist_ok=True)
for nombre, consulta in consultas.items():
    consulta = consulta.replace("__SILVER__.", "silver_").replace("__GOLD__.", "gold_")
    (destino / (nombre + ".sql")).write_text(consulta.strip() + "\n", encoding="utf-8")
print("CONSULTAS_EXTRAIDAS", len(consultas))
