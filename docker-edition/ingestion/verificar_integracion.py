"""Comprobaciones acotadas de la integración en el volumen de validación aislado."""
import hashlib
import json
import sys
import time
from pathlib import Path

raiz = Path("/opt/six/data")
modo, hash_1, hash_2 = sys.argv[1:4]
eventos = raiz / "landing/json"
rec = raiz / "landing/rec"

def sha(ruta: Path) -> str:
    return hashlib.sha256(ruta.read_bytes()).hexdigest()

def completo() -> bool:
    return all((eventos / f"{valor}.json").is_file() for valor in (hash_1, hash_2))

if modo == "recuperar":
    objetivo = eventos / f"{hash_1}.json"
    if not completo():
        raise ValueError("Los eventos esperados no existen")
    objetivo.unlink()
    print("Evento de prueba retirado para comprobar recuperación")
    sys.exit(0)

limite = time.monotonic() + 180
while time.monotonic() < limite:
    if completo():
        manifiesto = raiz / "ingesta/manifiesto.json"
        if manifiesto.exists() and json.loads(manifiesto.read_text(encoding="utf-8"))["registros"].get(hashlib.sha256(b"REC invalido").hexdigest(), {}).get("estado") == "ERROR" and (raiz / "quarantine" / (hashlib.sha256(b"REC invalido").hexdigest() + ".json")).is_file():
            break
    time.sleep(2)
else:
    raise TimeoutError("No se recibieron los eventos y el error esperados")
archivos = list(eventos.glob("*.json"))
assert {p.stem for p in archivos} == {hash_1, hash_2}
assert sha(rec / "r01.rec") == hash_1
assert sha(rec / "copia-r01.rec") == hash_1
assert sha(rec / "r02.rec") == hash_2
assert (rec / "incompleto.tmp").is_file()
registros = json.loads((raiz / "ingesta/manifiesto.json").read_text(encoding="utf-8"))["registros"]
assert registros[hash_1]["estado"] == registros[hash_2]["estado"] == "PROCESADO"
assert hashlib.sha256(b"parcial").hexdigest() not in registros
hash_invalido = hashlib.sha256(b"REC invalido").hexdigest()
assert registros[hash_invalido]["estado"] == "ERROR"
assert sha(rec / "invalido.rec") == hash_invalido
assert sha(raiz / "quarantine" / f"{hash_invalido}.rec") == hash_invalido
estado = json.loads((raiz / "ingesta/reintentos.json").read_text(encoding="utf-8"))
assert estado["registros"][hash_invalido]["estado"] == "RECHAZADO"
assert estado["registros"][hash_invalido]["intentos"] == 3
for ruta in archivos:
    contenido = ruta.read_bytes()
    assert contenido.count(b"\n") == 1
    evento = json.loads(contenido)
    assert set(evento) == {"version_contrato", "sha256_rec", "sha256_json", "ruta_rec", "ruta_json", "fecha_utc", "commit_parser", "sha256_parser", "estado", "json_original"}
    assert evento["version_contrato"] == 1 and evento["estado"] == "PROCESADO"
    assert hashlib.sha256(evento["json_original"].encode("utf-8")).hexdigest() == evento["sha256_json"]
    assert evento["sha256_rec"] == ruta.stem
    assert evento["sha256_json"] == registros[ruta.stem]["sha256_json"]
print("VALIDACION_D04_CORRECTA", modo, sorted(p.stem for p in archivos))

