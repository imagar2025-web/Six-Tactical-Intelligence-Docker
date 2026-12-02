"""Fixtures exclusivamente sintéticas en un volumen nuevo reservado a D05."""
import argparse
import hashlib
import json
import os
import tempfile
from pathlib import Path


def escribir(ruta: Path, datos: dict, reemplazar: bool = False) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    temporal = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=ruta.parent, delete=False) as archivo:
            temporal = Path(archivo.name)
            json.dump(datos, archivo, ensure_ascii=False)
            archivo.write("\n")
            archivo.flush()
            os.fsync(archivo.fileno())
        if reemplazar:
            os.replace(temporal, ruta)
        else:
            os.link(temporal, ruta)
    finally:
        if temporal is not None:
            temporal.unlink(missing_ok=True)


def main() -> None:
    argumentos = argparse.ArgumentParser(description="Fixtures sintéticas aisladas D05; no representan partidas")
    argumentos.add_argument("accion", choices=("preparar", "publicar", "duplicar", "conflicto", "hash_incorrecto"))
    opciones = argumentos.parse_args()
    base = Path("/opt/six/data")
    manifiesto = base / "ingesta/manifiesto.json"
    marca = base / ".fixtures_sinteticas_d05"
    clave = hashlib.sha256(b"REC SINTETICO D05; NO ES UNA PARTIDA").hexdigest()
    texto = '{"fixture_sintetica_d05":true,"texto":"ñ\\n"}'
    registro = dict(sha256_rec=clave, sha256_json=hashlib.sha256(texto.encode()).hexdigest(), ruta_rec="sintetico_d05.rec", ruta_json=f"raw/{clave}.json", commit_parser="b"*40, sha256_parser="c"*64, fecha_utc="2026-12-01T00:00:00+00:00", estado="PROCESADO", error=None)
    if opciones.accion == "preparar":
        if manifiesto.exists() or marca.exists() or any((base / "landing/json").glob("**/*.json")):
            raise ValueError("La fixture exige un volumen sin manifiesto ni eventos")
        marca.write_text("SOLO PRUEBAS SINTETICAS D05\n", encoding="utf-8")
        error = dict(registro, estado="ERROR", ruta_json=None, sha256_json=None, error="Error sintético")
        escribir(manifiesto, {"version": 1, "registros": {clave: error}})
    else:
        if not marca.is_file():
            raise ValueError("Volumen no reservado a fixtures sintéticas")
        anterior = json.loads(manifiesto.read_text(encoding="utf-8"))
        if set(anterior["registros"]) != {clave}:
            raise ValueError("El manifiesto contiene datos ajenos a la fixture")
        evento = {k: v for k, v in registro.items() if k != "error"}
        evento.update(version_contrato=1, json_original=texto)
        if opciones.accion == "publicar":
            escribir(manifiesto, {"version": 1, "registros": {clave: registro}}, True)
            escribir(base / "landing/json" / f"{clave}.json", evento)
        else:
            if anterior["registros"][clave]["estado"] != "PROCESADO":
                raise ValueError("Publicar primero la fixture")
            if opciones.accion == "conflicto":
                evento["json_original"] = '{"fixture_sintetica_d05":"conflicto"}'
                evento["sha256_json"] = hashlib.sha256(evento["json_original"].encode()).hexdigest()
            if opciones.accion == "hash_incorrecto":
                evento["sha256_json"] = "0" * 64
            escribir(base / "landing/json" / f"prueba={opciones.accion}" / f"{clave}.json", evento)
    print("FIXTURE_SINTETICA_D05", opciones.accion, clave)


if __name__ == "__main__":
    main()
