"""Arma los capítulos del informe final desde sus plantillas (CLAUDE.md, regla 4).

- Plantillas: ``docs/informe_final/capitulos/NN_nombre.md``, con marcadores:
  - ``{{clave}}``: un valor de ``valores.py`` (falla si la clave no existe);
  - ``{{tabla:id}}``, ``{{figura:id}}`` y ``{{ec:id}}``: número de tabla, figura o ecuación, asignado en
    orden de primera aparición a lo largo de todos los capítulos (APA: Tabla 1, Tabla 2, …).
- Salida: ``docs/informe_final/generado/NN_nombre.md`` (no se edita a mano).
- Revisión de números escritos a mano: lista las cifras de la plantilla que quedan fuera de los marcadores
  y que no están en la lista de constantes teóricas permitidas (por ejemplo 7/8 o t = 1). Con ``--estricto``
  falla si hay alguna.

Uso: python scripts/informe/armar.py [--estricto] [capítulo ...]
"""

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from valores import valores  # noqa: E402

from oraculo_ada import rutas  # noqa: E402

CAPITULOS = rutas.RAIZ / "docs" / "informe_final" / "capitulos"
GENERADO = rutas.RAIZ / "docs" / "informe_final" / "generado"
MARCADOR = re.compile(r"\{\{\s*([^{}\s]+)\s*\}\}")
NUMERADOS = ("tabla", "figura", "ec")

# Cifras que pueden aparecer escritas en la plantilla porque no son resultados: años de las citas, números
# de capítulo y sección, y constantes de las definiciones y demostraciones.
PERMITIDO = re.compile(
    r"\(\s*[^()]*?\b(19|20)\d{2}[a-z]?\b[^()]*\)"      # citas APA con año, p. ej. (Håstad, 2001)
    r"|\b(19|20)\d{2}\b"                              # años sueltos en el texto de una cita narrativa
    r"|§\s*\d+(\.\d+)*"                               # referencias a secciones
    r"|\b(Secci[oó]n(es)?|Cap[ií]tulos?|Ap[eé]ndices?)\s+\d+(\.\d+)*(\s*(y|,)\s*\d+(\.\d+)*)*"  # referencias cruzadas
    r"|\b(Teorema|Proposici[oó]n|Lema|Corolario|Definici[oó]n)\s+\d+(\.\d+)*"  # resultados numerados
    r"|\bp\.\s*\d+"                                # páginas de una cita
    r"|\b(MAX-)?E?\d+-SAT\b"                       # nombres de problemas (3-SAT, MAX-E3-SAT)
    r"|\b[17]/8\b|1 − 1/e|\(1/2\)³"                # constantes de las cotas teóricas
    r"|[A-Za-zσ]_\{?\d+\}?"                          # subíndices (x_1, i_2, S_{c_1})
    r"|^\s*\d+\.\s"                                  # numeración de listas
    r"|«[^»]*»"                                       # texto citado literalmente
    r"|`[^`]*`"                                       # código y nombres de archivo
    r"|\b[A-Za-zÁÉÍÓÚáéíóúñ]+\d+\b"                   # subíndices pegados (k1, i2, O5)
    r"|^#+ .*$"                                       # títulos
    , re.MULTILINE)


def numerar(plantillas):
    contador = {t: 0 for t in NUMERADOS}
    numeros = {}
    for texto in plantillas:
        for clave in MARCADOR.findall(texto):
            tipo = clave.split(":")[0]
            if tipo in NUMERADOS and clave not in numeros:
                contador[tipo] += 1
                numeros[clave] = str(contador[tipo])
    return numeros


def llenar(texto, tabla, numeros, archivo):
    def reemplazo(m):
        clave = m.group(1)
        if clave in numeros:
            return numeros[clave]
        if clave not in tabla:
            raise KeyError(f"{archivo}: clave desconocida {{{{{clave}}}}}")
        return tabla[clave]
    return MARCADOR.sub(reemplazo, texto)


def cifras_sueltas(texto, permitidas):
    sin = MARCADOR.sub(" ", texto)
    sin = PERMITIDO.sub(" ", sin)
    hallazgos = []
    for i, linea in enumerate(sin.splitlines(), 1):
        for m in re.finditer(r"\d+(?:[.,]\d+)*", linea):
            if m.group(0) not in permitidas:
                hallazgos.append((i, m.group(0), linea.strip()[:100]))
    return hallazgos


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("capitulos", nargs="*")
    p.add_argument("--estricto", action="store_true")
    args = p.parse_args(argv)
    archivos = sorted(CAPITULOS.glob("*.md"))
    textos = {a: a.read_text(encoding="utf-8") for a in archivos}
    numeros = numerar(textos.values())
    tabla = valores()
    # Constantes de la teoría que pueden escribirse (definiciones, demostraciones, notación).
    ruta = CAPITULOS / "constantes_permitidas.txt"
    lineas = ruta.read_text(encoding="utf-8").splitlines() if ruta.exists() else []
    permitidas = {x for linea in lineas for x in linea.split("#")[0].split()}
    GENERADO.mkdir(parents=True, exist_ok=True)
    total = 0
    for a in archivos:
        if args.capitulos and not any(c in a.name for c in args.capitulos):
            continue
        (GENERADO / a.name).write_text(llenar(textos[a], tabla, numeros, a.name), encoding="utf-8")
        sueltas = cifras_sueltas(textos[a], permitidas)
        total += len(sueltas)
        print(f"{a.name}: generado; cifras fuera de marcadores no permitidas: {len(sueltas)}")
        for linea, cifra, contexto in sueltas:
            print(f"   línea {linea}: «{cifra}»  ← {contexto}")
    if args.estricto and total:
        sys.exit(1)


if __name__ == "__main__":
    main()
