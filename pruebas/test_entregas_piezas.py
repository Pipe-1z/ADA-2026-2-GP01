"""Cada entrega por pieza (entregas/*.json) tiene el formato de entrega.json y coincide con su resultado."""

import json

from oraculo_ada import rutas
from oraculo_ada.oraculos.tabla import OraculoTabla
from oraculo_ada.registro import cargar_resultado

PIEZAS = ["entrega_sh_temperatura", "entrega_coordenadas_recocido", "entrega_uniforme_ucb1"]


def _leer(ruta):
    return json.loads((rutas.RAIZ / ruta).read_text(encoding="utf-8"))


def test_formato_igual_al_de_entrega_json():
    principal = _leer("entrega.json")
    for nombre in PIEZAS:
        e = _leer(f"entregas/{nombre}.json")
        assert list(e) == list(principal) and list(e["config"]) == list(principal["config"])
        assert e["grupo"] == principal["grupo"] and e["semana"] == principal["semana"]
        assert all(isinstance(e["config"][r], int) for r in list(e["config"])[:-1])
        assert isinstance(e["config"]["temperatura"], float)


def test_cada_archivo_coincide_con_su_resultado():
    datos = cargar_resultado("entregas_piezas")["datos"]
    tabla = OraculoTabla.desde_archivo(rutas.RAIZ / "resultados" / "fase7_tabla_subespacio.json")
    for nombre in PIEZAS:
        e = _leer(f"entregas/{nombre}.json")
        assert e == datos[nombre]["contenido"]
        assert e["config"] == {r: datos[nombre]["config"][r] for r in e["config"]}
        if datos[nombre]["alcance"] == "subespacio de 32":
            c = tabla.oficial(tabla.config([e["config"][r] for r in tabla.ranuras])) if hasattr(tabla, "oficial") \
                else tabla.config([e["config"][r] for r in tabla.ranuras])
            assert tabla.evaluar(c, tabla.instancias).precision == datos[nombre]["precision_busqueda"]


def test_la_de_sh_temperatura_es_la_entrega_principal_de_la_fase_7():
    assert _leer("entregas/entrega_sh_temperatura.json") == _leer("entrega.json")
    assert cargar_resultado("fase7_estrategia")["datos"]["mejor_config"] == _leer("entrega.json")["config"]
