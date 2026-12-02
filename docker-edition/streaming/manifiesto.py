"""Lectura de una instantánea completa del manifiesto D04."""
from pathlib import Path
from contrato import leer_json, validar_registro


def leer_manifiesto(ruta: Path, contenido: bytes | None = None) -> list[dict]:
    if contenido is None and not ruta.exists():
        return []
    datos = leer_json((contenido if contenido is not None else ruta.read_bytes()).decode("utf-8"))
    if not isinstance(datos, dict) or set(datos) != {"version", "registros"} or type(datos["version"]) is not int or datos["version"] != 1 or not isinstance(datos["registros"], dict):
        raise ValueError("Manifiesto incompatible")
    filas = []
    campos = {"sha256_rec", "sha256_json", "ruta_rec", "ruta_json", "commit_parser", "sha256_parser", "fecha_utc", "estado", "error"}
    for clave, registro in datos["registros"].items():
        if not isinstance(registro, dict) or set(registro) != campos or registro["sha256_rec"] != clave:
            raise ValueError("Registro de manifiesto incompatible")
        validar_registro(registro)
        if registro["error"] is not None and not isinstance(registro["error"], str):
            raise ValueError("Error no textual")
        filas.append(registro)
    return filas
