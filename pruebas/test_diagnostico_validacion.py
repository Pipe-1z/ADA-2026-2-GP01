"""Diagnóstico de la validación (scripts/diagnostico_validacion.py) y versiones fijadas en los notebooks."""

import json

import pytest

from oraculo_ada import rutas
from oraculo_ada.hardware import info_hardware


@pytest.fixture
def diag(monkeypatch):
    monkeypatch.syspath_prepend(str(rutas.RAIZ / "scripts"))
    import diagnostico_validacion

    return diagnostico_validacion


IDS = {"7", "12", "123"}


def clave(i):
    return f"Qwen/Qwen3-1.7B|c334c72e|{i}|1"


def test_id_de_la_clave(diag):
    assert diag.id_de(clave("12"), IDS) == "12" and diag.id_de(clave("123"), IDS) == "123"
    with pytest.raises(ValueError):
        diag.id_de(clave("999"), IDS)


def test_comparar_separa_texto_y_veredicto(diag):
    ref = {clave("7"): [1, None, "hola"], clave("12"): [0, "p:x", "uno"], clave("123"): [1, None, "abc"]}
    nuevo = {clave("7"): [1, None, "hola"],              # igual
             clave("12"): [1, None, "uno"],               # mismo texto, otro veredicto
             clave("123"): [0, "q:y", "abd"]}             # otro texto y otro veredicto
    c = diag.comparar(nuevo, ref, IDS)
    assert (c["mismo_texto"], c["texto_distinto"]) == (2, 1)
    assert c["mismo_texto_veredicto_distinto"] == 1 and c["texto_distinto_veredicto_distinto"] == 1
    assert c["aciertos"] == {"referencia": 2, "nuevo": 2} and sorted(c["cambian_de_veredicto"]) == ["12", "123"]
    distinta = next(f for f in c["diferencias"] if f["id"] == "123")
    assert distinta["primer_caracter_distinto"] == 2
    assert diag.comparar({clave("7"): [1, None, "x"]}, {}, IDS)["sin_par_en_la_referencia"] == ["7"]


def test_plan_del_repositorio_coincide_con_el_codigo(diag):
    guardado = json.loads((rutas.RAIZ / "resultados" / "fase7_diagnostico_validacion_plan.json").read_text(encoding="utf-8"))
    assert {k: guardado.get(k) for k in diag.PLAN} == diag.PLAN
    assert set(diag.PLAN["corridas"]) == {"transformers-5.24.1", "transformers-5.25.0"}


def test_notebooks_fijan_las_versiones_del_plan(diag):
    fijadas = dict(diag.PLAN["versiones_fijadas_en_las_dos"], transformers="5.24.1")
    for nombre in ("notebook_evaluacion.ipynb", "lanzador_fase7.ipynb"):
        nb = json.loads((rutas.RAIZ / "notebooks" / nombre).read_text(encoding="utf-8"))
        codigo = "".join("".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code")
        assert "pip install -q -U" not in codigo, nombre
        for paquete, version in fijadas.items():
            assert f'"{paquete}=={version}"' in codigo, (nombre, paquete)
        assert "a4cd966a9e202843baba653115045e6fd6f473db" in codigo


def test_metadatos_registran_versiones_de_paquetes():
    paquetes = info_hardware()["paquetes"]
    assert "transformers" in paquetes and "nltk" in paquetes


def test_la_semilla_de_la_clave_no_se_confunde_con_el_id_1(diag):
    # Fallo de la corrida del 3-dic: la clave termina en la semilla 1 y "1" también es un id de validación.
    ids = {"1", "315"}
    assert diag.id_de("Qwen/Qwen3-1.7B|b28b4bcb|315|1", ids) == "315"
    assert diag.id_de("Qwen/Qwen3-1.7B|b28b4bcb|1|1", ids) == "1"
