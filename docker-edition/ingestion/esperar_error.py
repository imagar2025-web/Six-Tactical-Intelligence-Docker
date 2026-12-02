"""Espera que el fallo del REC sintético quede registrado."""
import hashlib
import json
import time
from pathlib import Path

ruta = Path("/opt/six/data/ingesta/manifiesto.json")
clave = hashlib.sha256(b"REC invalido").hexdigest()
limite = time.monotonic() + 120
while time.monotonic() < limite:
    if ruta.exists():
        registros = json.loads(ruta.read_text(encoding="utf-8"))["registros"]
        if registros.get(clave, {}).get("estado") == "ERROR":
            print("Error sintético registrado")
            break
    time.sleep(1)
else:
    raise TimeoutError("Error sintético no registrado")
