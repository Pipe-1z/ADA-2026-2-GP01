"""El código de notebook_evaluacion.ipynb es exactamente el que produjo sus salidas guardadas (regla 18)."""

import importlib.util
import json

from oraculo_ada import rutas

spec = importlib.util.spec_from_file_location("huella", rutas.RAIZ / "scripts" / "fase9_huella_notebook.py")
huella = importlib.util.module_from_spec(spec)
spec.loader.exec_module(huella)


def test_el_codigo_del_notebook_coincide_con_su_ejecucion_guardada():
    assert huella.diferencias() == []


def test_un_cambio_en_el_codigo_o_una_celda_sin_ejecutar_se_detecta(tmp_path):
    nb = json.loads((rutas.RAIZ / huella.NOTEBOOK).read_text(encoding="utf-8"))
    codigo = [c for c in nb["cells"] if c["cell_type"] == "code"]
    codigo[2]["source"].append("\n# comentario agregado después de la corrida")
    codigo[3]["outputs"] = []
    ruta = tmp_path / "nb.ipynb"
    ruta.write_text(json.dumps(nb), encoding="utf-8")
    malas = huella.diferencias(ruta)
    assert any("no es el de la ejecución guardada" in m for m in malas)
    assert any("sin salidas guardadas" in m for m in malas)
