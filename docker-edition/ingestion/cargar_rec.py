"""Recibe REC por stdin y lo publica atómicamente sin reemplazo."""
import base64
import hashlib
import os
import shutil
import sys
import tempfile
from pathlib import Path
from typing import BinaryIO


def publicar(origen: BinaryIO, nombre: str, hash_esperado: str, entrada: Path, temporales: Path) -> None:
    """Publica un REC después de verificar su integridad y limpia el temporal."""
    if Path(nombre).name != nombre or not nombre.lower().endswith(".rec"):
        raise ValueError("Nombre de REC inválido")
    entrada.mkdir(parents=True, exist_ok=True)
    temporales.mkdir(parents=True, exist_ok=True)
    temporal = None
    try:
        with tempfile.NamedTemporaryFile(dir=temporales, delete=False) as salida:
            temporal = Path(salida.name)
            shutil.copyfileobj(origen, salida)
            salida.flush()
            os.fsync(salida.fileno())
        if hashlib.sha256(temporal.read_bytes()).hexdigest() != hash_esperado:
            raise ValueError("El hash recibido no coincide con el origen")
        os.link(temporal, entrada / nombre)
        print(f"REC publicado: {nombre}")
    finally:
        if temporal is not None:
            temporal.unlink(missing_ok=True)


def main() -> None:
    nombre = base64.b64decode(sys.argv[1], validate=True).decode("utf-8")
    publicar(sys.stdin.buffer, nombre, sys.argv[2], Path("/opt/six/data/landing/rec"), Path("/opt/six/data/ingesta/temporales_rec"))


if __name__ == "__main__":
    main()
