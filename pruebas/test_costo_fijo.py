"""Pruebas de scripts/fase8_costo_fijo.py (informe §6.4)."""

import importlib.util

import pytest

from oraculo_ada import rutas
from oraculo_ada.registro import cargar_resultado

spec = importlib.util.spec_from_file_location("fase8_costo_fijo", rutas.RAIZ / "scripts" / "fase8_costo_fijo.py")
cf = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cf)


def test_calendario_del_plan_coincide_con_las_consultas_por_ronda_de_filtro():
    """n₀ = 2 sobre 490 vecinos: 3.754 consultas, las del plan de la Fase 7 (consultas_por_ronda_de_filtro)."""
    plan = cargar_resultado("fase7_estrategia")["parametros"]["consultas_por_ronda_de_filtro"]
    assert cf.calendario_sh(490, 2, 100)["consultas"] == plan


@pytest.mark.parametrize("num,n0,n", [(2, 1, 4), (8, 2, 16), (5, 3, 10), (490, 2, 100), (64, 100, 100)])
def test_calendario_cuenta_evaluaciones_y_consultas(num, n0, n):
    """E = Σ_r |S_r| (rondas con instancias nuevas) + completar al ganador; Q = Σ_r |S_r|·(n_r − n_{r−1}) + resto."""
    rondas = cf.rondas_sh(num, n0, n)
    E = Q = previo = 0
    for s, nr in rondas:
        E += s if nr > previo else 0
        Q += s * (nr - previo)
        previo = nr
    E += previo < n
    Q += n - previo
    c = cf.calendario_sh(num, n0, n)
    assert (c["evaluaciones"], c["consultas"]) == (E, Q)


def test_con_costo_fijo_la_fraccion_de_tiempo_supera_a_la_de_consultas():
    """La conclusión de §6.4: con a > 0, SH ahorra menos tiempo que consultas, y más cuanto menor es n₀."""
    d = cf.calcular()
    assert d["a"] > 0
    filas = d["successive_halving"]["filas"]
    for r in filas:
        assert r["fraccion_tiempo_frente_a_completo"] > r["fraccion_consultas_frente_a_completo"]
    costo_fijo = [r["fraccion_del_tiempo_en_costo_fijo"] for r in sorted(filas, key=lambda r: r["n0"])]
    assert costo_fijo == sorted(costo_fijo, reverse=True)
    medido = [r["segundos_por_consulta"] for r in d["medido"]]
    assert medido == sorted(medido, reverse=True)          # medido: menos instancias, más s por consulta
