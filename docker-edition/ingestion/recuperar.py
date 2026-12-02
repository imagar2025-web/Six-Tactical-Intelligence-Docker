"""Autoriza un nuevo ciclo de intentos para un contenido rechazado."""
import fcntl
import json
import re
import sys
from pathlib import Path
from politica import guardar_atomico

hash_rec = sys.argv[1]
if not re.fullmatch(r"[0-9a-f]{64}", hash_rec):
    raise ValueError("Hash inválido")
base = Path("/opt/six/data/ingesta")
with (base / ".ingestion.lock").open("a") as bloqueo:
    try:
        fcntl.flock(bloqueo, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError as error:
        raise RuntimeError("Detener ingestion antes de autorizar un reintento") from error
    ruta = base / "reintentos.json"
    estado = json.loads(ruta.read_text(encoding="utf-8"))
    registro = estado["registros"].get(hash_rec)
    if not registro or registro["estado"] != "RECHAZADO":
        raise ValueError("No existe un rechazo para ese hash")
    registro["estado"] = "ESPERA"
    registro["intentos"] = 0
    registro["proximo_intento"] = 0
    guardar_atomico(ruta, estado)
    print(f"Reintento autorizado: {hash_rec}")
