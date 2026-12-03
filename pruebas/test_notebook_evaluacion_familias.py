"""El código del notebook de evaluación funciona con familias de restricciones que no están en
datos_visibles.json (test privado), sin GPU.

Se ejecuta el código real de las celdas 4 (localizar datos), 5 (evaluación) y 6 (guardar el resultado) de
notebooks/notebook_evaluacion.ipynb con un oráculo de reemplazo que devuelve trazas con la forma de las del
oráculo del curso (``id``, ``violo``, ``salida``). Lo que no se prueba aquí: si los verificadores del curso
conocen la restricción nueva; eso depende del parámetro ``registros`` del ``Oraculo`` (notas, sección 15).
"""

import json
import os
from types import SimpleNamespace

import pytest

from oraculo_ada import rutas

NB = rutas.RAIZ / "notebooks" / "notebook_evaluacion.ipynb"
NUEVAS = ["familia_nueva:regla_inventada", "sinprefijo", "otra.familia:con:dos_puntos"]


def celda(texto):
    celdas = [c for c in json.loads(NB.read_text(encoding="utf-8"))["cells"] if c["cell_type"] == "code"]
    return next("".join(c["source"]) for c in celdas if texto in "".join(c["source"]))


class OraculoDeReemplazo:
    """Falla cada instancia en su primera restricción; aprueba las que no traen ninguna conocida."""

    def evaluar(self, config, instancias, semilla=1):
        trazas = [{"id": x["id"], "violo": x["ids"][0], "salida": "texto"} for x in instancias if x["ids"]]
        return SimpleNamespace(precision=1 - len(trazas) / len(instancias), trazas=trazas)


@pytest.fixture
def instancias_privadas(tmp_path):
    datos = [
        {"prompt": "p0", "ids": [NUEVAS[0]], "kwargs": [{}], "familia": "familia_nueva", "id": 9001},
        {"prompt": "p1", "ids": [NUEVAS[1], "startend:quotation"], "kwargs": [{}, {}], "id": "x-2"},
        {"prompt": "p2", "ids": [NUEVAS[2]], "kwargs": [{}], "split": "prueba", "id": 9003},
        {"prompt": "p3", "ids": [], "kwargs": [], "id": 9004},
    ]
    ruta = tmp_path / "test_privado.json"
    ruta.write_text(json.dumps(datos), encoding="utf-8")
    return ruta


def test_familias_desconocidas_no_rompen_el_notebook(instancias_privadas, tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("DATOS_PRIVADOS", str(instancias_privadas))
    entorno = {"json": json, "os": os, "oraculo": OraculoDeReemplazo(), "config": {"rol": 5},
               "SEMILLA": 1, "RANURAS": ["rol"], "validacion": [], "VERSIONES": {"transformers": "prueba"},
               "entrega": {"grupo": "G01", "semana": 16, "config": {"rol": 5}}}
    for texto in ("es_archivo_de_instancias", "from collections import Counter", "resultado = {"):
        exec(compile(celda(texto), NB.name, "exec"), entorno)     # el código real de la celda

    resultado = json.loads((tmp_path / "resultado_evaluacion.json").read_text(encoding="utf-8"))
    assert resultado["instancias"] == 4 and resultado["precision"] == pytest.approx(0.25)
    assert resultado["fallos_por_familia"] == {"familia_nueva": 1, "sinprefijo": 1, "otra.familia": 1}
    assert resultado["fuente"].startswith("datos de prueba") and resultado["semana"] == 16
    assert "familia_nueva" in capsys.readouterr().out


def test_el_codigo_del_notebook_no_tiene_listas_fijas_de_familias():
    codigo = "".join(celda(t) for t in ("es_archivo_de_instancias", "from collections import Counter", "resultado = {"))
    for familia in ("keywords", "detectable_format", "startend", "change_case", "punctuation"):
        assert familia not in codigo
