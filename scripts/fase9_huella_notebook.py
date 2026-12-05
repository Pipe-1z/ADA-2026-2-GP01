"""Fase 9: huella del código del notebook de evaluación tal como se ejecutó en la T4 (regla 18).

Guarda en ``resultados/fase9_notebook_evaluacion_codigo.json`` el SHA-256 del código de cada celda de
``notebooks/notebook_evaluacion.ipynb`` en la corrida final (5-dic-2026) y comprueba que el notebook del
repositorio conserve exactamente ese código, ejecutado en orden y con salidas guardadas.

Uso:
    python scripts/fase9_huella_notebook.py --registrar   # solo al guardar una corrida nueva
    python scripts/fase9_huella_notebook.py               # comprueba (también lo hace la prueba)
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from oraculo_ada import rutas  # noqa: E402
from oraculo_ada.registro import cargar_resultado, guardar_resultado  # noqa: E402

NOTEBOOK = "notebooks/notebook_evaluacion.ipynb"
NOMBRE = "fase9_notebook_evaluacion_codigo"
FECHA_EJECUCION = "2026-12-05"      # corrida final en Colab con GPU T4 (semana 16)


def huella(ruta=None):
    """Lista de celdas de código: posición, contador de ejecución, si tiene salidas y SHA-256 del código."""
    nb = json.loads(Path(ruta or rutas.RAIZ / NOTEBOOK).read_text(encoding="utf-8"))
    return [{"celda": i, "ejecucion": c.get("execution_count"), "con_salidas": bool(c.get("outputs")),
             "sha256": hashlib.sha256("".join(c["source"]).encode("utf-8")).hexdigest()}
            for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code"]


def diferencias(ruta=None, registrada=None):
    """Diferencias entre el notebook y la huella registrada; lista vacía si coinciden."""
    actual = huella(ruta)
    registrada = registrada if registrada is not None else cargar_resultado(NOMBRE)["datos"]["celdas"]
    malas = []
    if len(actual) != len(registrada):
        malas.append(f"{len(actual)} celdas de código; la ejecución guardada tenía {len(registrada)}")
    for a, r in zip(actual, registrada):
        if a["sha256"] != r["sha256"] or a["celda"] != r["celda"]:
            malas.append(f"celda {a['celda']}: el código no es el de la ejecución guardada")
    ejec = [a["ejecucion"] for a in actual]
    if ejec != list(range(1, len(actual) + 1)):
        malas.append(f"las celdas no se ejecutaron en orden en una sola sesión: {ejec}")
    malas += [f"celda {a['celda']}: sin salidas guardadas" for a in actual if not a["con_salidas"]]
    return malas


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--registrar", action="store_true", help="registrar la huella del notebook actual")
    args = ap.parse_args(argv)
    if args.registrar:
        texto = (rutas.RAIZ / NOTEBOOK).read_bytes()
        ruta = guardar_resultado(
            NOMBRE, descripcion="Huella del código del notebook de evaluación en su corrida final en la T4",
            parametros={"notebook": NOTEBOOK, "fecha_ejecucion": FECHA_EJECUCION}, semilla=None,
            datos={"sha256_archivo": hashlib.sha256(texto).hexdigest(), "celdas": huella()})
        print("huella registrada en", ruta)
    malas = diferencias()
    if malas:
        sys.exit("El notebook de evaluación no coincide con su ejecución guardada:\n- " + "\n- ".join(malas))
    print("El código del notebook de evaluación coincide con su ejecución guardada.")


if __name__ == "__main__":
    main()
