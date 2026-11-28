"""Integridad del caché del oráculo del curso, tratado como archivo de datos (CLAUDE.md, regla 12).

El oráculo del curso vuelca el caché completo a un JSON. Si la sesión se corta justo durante esa
escritura, el archivo puede quedar truncado, y Google Drive puede subir un archivo y no otro.
Como ``oraculo.py`` no se modifica, aquí se protege desde fuera: se comprueba que el archivo se lee
bien antes de usarlo, se guarda un respaldo y, si está dañado, se restaura el último respaldo.
"""

import json
import os
import re
import shutil
import time
from pathlib import Path

TEXTOS_DE_ERROR = re.compile(r"out of memory|CUDA error|Traceback \(most recent call last\)|RuntimeError", re.I)
LARGO_MINIMO = 5


class CacheDanado(RuntimeError):
    """El caché no se puede leer y no hay un respaldo válido."""


def leer_cache(ruta):
    """Lee el caché y comprueba su forma: ``{clave: [0 | 1, restricción o None, texto]}``."""
    datos = json.loads(Path(ruta).read_text(encoding="utf-8"))
    if not isinstance(datos, dict):
        raise ValueError("el caché no es un diccionario")
    for clave, v in datos.items():
        if not (isinstance(v, list) and len(v) == 3 and v[0] in (0, 1) and isinstance(v[2], str)):
            raise ValueError(f"entrada con forma inesperada: {clave}")
    return datos


def revisar_cache(ruta):
    """Cuenta respuestas, respuestas vacías o muy cortas y respuestas con texto de error."""
    datos = leer_cache(ruta)
    return {
        "respuestas": len(datos),
        "vacias_o_menos_de_5_caracteres": sum(len(v[2].strip()) < LARGO_MINIMO for v in datos.values()),
        "con_texto_de_error": sum(bool(TEXTOS_DE_ERROR.search(v[2])) for v in datos.values()),
    }


def escribir_atomico(ruta, texto):
    """Escribe en un temporal y lo renombra: nunca queda un archivo a medias con el nombre final."""
    ruta = Path(ruta)
    temporal = ruta.with_name(ruta.name + ".tmp")
    temporal.write_text(texto, encoding="utf-8")
    os.replace(temporal, ruta)


def ruta_respaldo(ruta):
    ruta = Path(ruta)
    return ruta.with_name(ruta.stem + "_respaldo.json")


def respaldar(ruta):
    """Copia el caché a ``<nombre>_respaldo.json`` si se lee bien. Devuelve el número de respuestas."""
    datos = leer_cache(ruta)
    destino = ruta_respaldo(ruta)
    temporal = destino.with_name(destino.name + ".tmp")
    shutil.copyfile(ruta, temporal)
    os.replace(temporal, destino)
    return len(datos)


def asegurar_cache(ruta):
    """Deja un caché legible en ``ruta`` antes de usarlo y lo respalda.

    Si está dañado (o tiene menos respuestas que el respaldo), lo aparta (``<nombre>.danado-<fecha>``) y restaura el respaldo. Un caché que
    no existe es válido (empieza vacío) salvo que haya un respaldo, que entonces se restaura.
    Devuelve ``{"respuestas", "restaurado"}``.
    """
    ruta, respaldo = Path(ruta), ruta_respaldo(ruta)
    try:
        guardadas = len(leer_cache(respaldo)) if respaldo.exists() else None
    except ValueError:
        guardadas = None                              # respaldo dañado: no sirve
    try:                                              # JSONDecodeError es un ValueError
        actuales, problema = (len(leer_cache(ruta)) if ruta.exists() else 0), None
    except ValueError as error:
        actuales, problema = -1, str(error)
    if guardadas is not None and guardadas > actuales:
        if ruta.exists():
            os.replace(ruta, ruta.with_name(f"{ruta.name}.danado-{time.strftime('%Y%m%d-%H%M%S')}"))
        shutil.copyfile(respaldo, ruta)
        print(f"AVISO: caché dañado o incompleto ({problema or f'{actuales} respuestas'}); se restauró el respaldo "
              f"con {guardadas} respuestas")
        return {"respuestas": guardadas, "restaurado": True}
    if problema:
        raise CacheDanado(f"{ruta} está dañado ({problema}) y no hay un respaldo válido")
    if ruta.exists():
        respaldar(ruta)
    return {"respuestas": actuales, "restaurado": False}
