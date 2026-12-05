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


# Formato real de las claves de los cachés aparte del 3-dic y ids como vienen en los datos (enteros).
CONFIG_HASH = "b28b4bcb"
INSTANCIAS = [{"id": 315}, {"id": 321}, {"id": 1}, {"id": 12}]


def clave(i):
    return f"Qwen/Qwen3-1.7B|{CONFIG_HASH}|{i}|1"


@pytest.fixture
def IDS(diag):
    return diag.ids_de(INSTANCIAS)


def test_id_de_la_clave_con_ids_enteros_y_el_formato_real(diag, IDS):
    assert IDS == {"315", "321", "1", "12"}
    assert diag.id_de("Qwen/Qwen3-1.7B|b28b4bcb|315|1", IDS) == "315"     # la clave que falló el 3-dic
    assert diag.id_de(clave(1), IDS) == "1" and diag.id_de(clave(12), IDS) == "12"
    for mala in (clave(999), "Qwen/Qwen3-1.7B|b28b4bcb|315", "Qwen/Qwen3-1.7B|315|b28b4bcb|1"):
        with pytest.raises(ValueError):
            diag.id_de(mala, IDS)
    with pytest.raises(ValueError):                    # el fallo real: ids enteros sin pasar a texto
        diag.id_de(clave(315), {x["id"] for x in INSTANCIAS})


def test_comparar_separa_texto_y_veredicto(diag, IDS):
    ref = {clave(315): [1, None, "hola"], clave(12): [0, "p:x", "uno"], clave(321): [1, None, "abc"]}
    nuevo = {clave(315): [1, None, "hola"],              # igual
             clave(12): [1, None, "uno"],                 # mismo texto, otro veredicto
             clave(321): [0, "q:y", "abd"]}               # otro texto y otro veredicto
    c = diag.comparar(nuevo, ref, IDS)
    assert (c["mismo_texto"], c["texto_distinto"]) == (2, 1)
    assert c["mismo_texto_veredicto_distinto"] == 1 and c["texto_distinto_veredicto_distinto"] == 1
    assert c["aciertos"] == {"referencia": 2, "nuevo": 2} and sorted(c["cambian_de_veredicto"]) == ["12", "321"]
    distinta = next(f for f in c["diferencias"] if f["id"] == "321")
    assert distinta["primer_caracter_distinto"] == 2
    assert diag.comparar({clave(315): [1, None, "x"]}, {}, IDS)["sin_par_en_la_referencia"] == ["315"]


def test_solo_comparar_de_punta_a_punta_con_los_ids_reales(diag, tmp_path):
    """El mismo camino que la celda de Colab: main() con --solo-comparar, ids de dividir() y claves reales."""
    import subprocess
    import sys

    rutas.preparar_modulos_del_curso()
    try:
        from ayudas import cargar_datos, dividir
        import oraculo  # noqa: F401  (el script lo importa; necesita open-instruct y sus dependencias)
    except ImportError as error:                          # sin open-instruct o sin dependencias
        pytest.skip(f"el oráculo del curso no se puede importar aquí: {error}")

    _, validacion = dividir(cargar_datos(str(rutas.RAIZ / "datos_visibles.json")))
    assert isinstance(validacion[0]["id"], int) and 315 in {x["id"] for x in validacion}
    cache, res = tmp_path / "cache", tmp_path / "resultados"
    cache.mkdir(), res.mkdir()
    principal = {clave(x["id"]): [0, "letters:letter_counting", f"texto {x['id']}"] for x in validacion}
    principal[clave(315)] = [1, None, "texto 315"]
    aparte = dict(principal)
    aparte[clave(315)] = [0, "paragraphs:paragraphs2", "texto 315 distinto"]      # cambia texto y veredicto
    aparte[clave(321)] = [1, None, "texto 321"]                                    # mismo texto, otro veredicto
    principal["Qwen/Qwen3-1.7B|c334c72e|483|1"] = [1, None, "otra configuración"]   # el principal tiene más
    (cache / "cache_oraculo.json").write_text(json.dumps(principal), encoding="utf-8")
    (cache / "cache_validacion_transformers-5.24.1.json").write_text(json.dumps(aparte), encoding="utf-8")
    for nombre in ("fase7_entrega.json", "fase7_tiempo.json"):
        (res / nombre).write_bytes((rutas.RAIZ / "resultados" / nombre).read_bytes())
    entorno = dict(__import__("os").environ, ORACULO_DIR_CACHE=str(cache), ORACULO_DIR_RESULTADOS=str(res),
                   PYTHONUTF8="1")
    salida = subprocess.run([sys.executable, str(rutas.RAIZ / "scripts" / "diagnostico_validacion.py"),
                             "--etiqueta", "transformers-5.24.1", "--solo-comparar"],
                            capture_output=True, text=True, encoding="utf-8", env=entorno)
    assert salida.returncode == 0, salida.stderr[-2000:]
    datos = json.loads((res / "fase7_diagnostico_validacion_transformers-5_24_1.json").read_text(encoding="utf-8"))
    c = datos["datos"]["comparacion_con_el_paso_entrega"]
    assert c["instancias"] == 87 and c["sin_par_en_la_referencia"] == []
    assert (c["mismo_texto"], c["texto_distinto"], c["mismo_texto_veredicto_distinto"]) == (86, 1, 1)
    assert sorted(c["cambian_de_veredicto"]) == ["315", "321"]
    assert c["aciertos"] == {"referencia": 1, "nuevo": 1} and datos["datos"]["consultas_generadas"] == 0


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
