"""Validación estricta del contrato D04 y esquemas Bronze académicos."""
import hashlib
import json
import re
from datetime import datetime
from pathlib import PurePosixPath
from urllib.parse import unquote, urlparse

COLUMNAS_RAW = "sha256_rec string, sha256_json string, ruta_rec string, ruta_json string, commit_parser string, sha256_parser string, fecha_extraccion string, fecha_ingesta timestamp, json_original string"
COLUMNAS_CONTROL = "sha256_rec string, sha256_json string, ruta_rec string, ruta_json string, commit_parser string, sha256_parser string, fecha_extraccion string, estado_extraccion string, error string"
COLUMNAS_EVENTO = "version_contrato int, sha256_rec string, sha256_json string, ruta_rec string, ruta_json string, fecha_utc string, commit_parser string, sha256_parser string, estado string, json_original string"
CAMPOS = set(nombre.split()[0] for nombre in COLUMNAS_EVENTO.split(", "))


def sin_repetidas(pares: list) -> dict:
    resultado = {}
    for clave, valor in pares:
        if clave in resultado:
            raise ValueError(f"Clave JSON repetida: {clave}")
        resultado[clave] = valor
    return resultado


def rechazar_constante(valor: str) -> None:
    raise ValueError(f"Constante JSON inválida: {valor}")


def leer_json(texto: str) -> object:
    return json.loads(texto, object_pairs_hook=sin_repetidas, parse_constant=rechazar_constante)


def validar_registro(datos: dict) -> None:
    for campo in ("sha256_rec", "sha256_parser"):
        if not isinstance(datos.get(campo), str) or not re.fullmatch("[0-9a-f]{64}", datos[campo]):
            raise ValueError(f"Hash inválido: {campo}")
    if not isinstance(datos.get("commit_parser"), str) or not re.fullmatch("[0-9a-f]{40}", datos["commit_parser"]):
        raise ValueError("Commit inválido")
    ruta = datos.get("ruta_rec")
    if not isinstance(ruta, str) or not ruta or "\\" in ruta or PurePosixPath(ruta).is_absolute() or ".." in PurePosixPath(ruta).parts:
        raise ValueError("Ruta REC insegura")
    fecha = datetime.fromisoformat(datos["fecha_utc"])
    if fecha.utcoffset() is None or fecha.utcoffset().total_seconds() != 0:
        raise ValueError("Fecha no UTC")
    if datos.get("estado") == "PROCESADO":
        if datos.get("ruta_json") != f"raw/{datos['sha256_rec']}.json" or not isinstance(datos.get("sha256_json"), str) or not re.fullmatch("[0-9a-f]{64}", datos["sha256_json"]):
            raise ValueError("Ruta o hash JSON incompatible")
    elif datos.get("estado") != "ERROR" or datos.get("ruta_json") is not None or datos.get("sha256_json") is not None:
        raise ValueError("Estado incompatible")


def validar_evento(texto: str, archivo: str) -> dict:
    datos = leer_json(texto)
    if not isinstance(datos, dict) or set(datos) != CAMPOS or type(datos["version_contrato"]) is not int or datos["version_contrato"] != 1:
        raise ValueError("Contrato incompatible")
    if any(not isinstance(datos[campo], str) for campo in CAMPOS - {"version_contrato"}):
        raise ValueError("Tipo de campo incompatible")
    validar_registro(datos)
    if datos["estado"] != "PROCESADO":
        raise ValueError("Evento no PROCESADO")
    if PurePosixPath(unquote(urlparse(archivo).path)).name != f"{datos['sha256_rec']}.json":
        raise ValueError("Nombre de archivo incompatible")
    leer_json(datos["json_original"])
    if hashlib.sha256(datos["json_original"].encode("utf-8")).hexdigest() != datos["sha256_json"]:
        raise ValueError("Integridad JSON incorrecta")
    return datos


def validar_particion(filas: object) -> object:
    for fila in filas:
        datos = validar_evento(fila.value, fila.archivo)
        yield tuple(datos[campo.split()[0]] for campo in COLUMNAS_EVENTO.split(", "))
