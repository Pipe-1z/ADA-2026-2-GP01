"""Pruebas de scripts/fase8_mcnemar.py (sin caché real ni GPU)."""

import importlib.util
import math

import pytest

from oraculo_ada import rutas

spec = importlib.util.spec_from_file_location("fase8_mcnemar", rutas.RAIZ / "scripts" / "fase8_mcnemar.py")
mc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mc)


@pytest.mark.parametrize("b,c,esperado", [(0, 0, 1.0), (4, 0, 0.125), (0, 4, 0.125), (3, 3, 1.0), (1, 4, 0.375)])
def test_mcnemar_exacta(b, c, esperado):
    assert mc.mcnemar_exacta(b, c) == pytest.approx(esperado)


def test_coincide_con_la_de_fase7_temperatura():
    """Mismo cálculo que el paso de temperatura: p = 0,125 con (0, 4) y 0,375 con (1, 4)."""
    from oraculo_ada.registro import cargar_resultado
    for d in cargar_resultado("fase7_temperatura")["datos"]["comparacion_con_0"].values():
        assert mc.mcnemar_exacta(d["pasan_solo_con_t"], d["pasan_solo_con_0"]) == pytest.approx(d["p_mcnemar_exacta"])


def test_comparar_tabla_2x2():
    ids = list(range(10))
    a, b = {"0", "1", "2", "3"}, {"2", "3", "4"}
    d = mc.comparar(a, b, ids)
    assert (d["pasan_las_dos"], d["solo_entregada"], d["solo_anterior"], d["fallan_las_dos"]) == (2, 2, 1, 5)
    assert d["p_mcnemar_exacta"] == pytest.approx(min(1, 2 * sum(math.comb(3, i) for i in range(2)) / 8))


def test_configuraciones_del_plan():
    assert mc.config(mc.PLAN["configuraciones"]["entregada"]) == {
        "rol": 5, "estrategia": 7, "formato": 0, "estilo": 5, "cierre": 1, "temperatura": 0.0}
