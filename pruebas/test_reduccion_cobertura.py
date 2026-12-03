"""Pruebas de docs/derivaciones/reduccion_cobertura_maxima.md (reducción reparada desde Cobertura Máxima).
Cada prueba cita el resultado que comprueba."""

import itertools
import random

import pytest

from oraculo_ada.algoritmos import backtracking, fuerza_bruta
from oraculo_ada.oraculos import desde_cobertura_maxima


def caso_al_azar(semilla, u, r, q, prob=0.35):
    rng = random.Random(semilla)
    conjuntos = [{e for e in range(u) if rng.random() < prob} for _ in range(r)]
    return conjuntos, desde_cobertura_maxima(conjuntos, u, q)


def cobertura(conjuntos, elegidos):
    return len(set().union(*(conjuntos[j] for j in elegidos)))


def mejor_cobertura(conjuntos, q):
    """Cobertura Máxima por fuerza bruta: q conjuntos distintos."""
    return max(cobertura(conjuntos, J) for J in itertools.combinations(range(len(conjuntos)), q))


CASOS = [(s, u, r, q) for s, (u, r, q) in enumerate([(6, 4, 2), (8, 5, 3), (10, 6, 2), (7, 3, 3), (9, 5, 1)])]


@pytest.mark.parametrize("semilla,u,r,q", CASOS)
def test_lema1_precision_por_u_es_la_cobertura(semilla, u, r, q):
    """Lema 1: para toda configuración c, Acc(c)·|U| = |S_{c_1} ∪ … ∪ S_{c_q}|, con repeticiones incluidas."""
    conjuntos, o = caso_al_azar(semilla, u, r, q)
    for c in itertools.product(range(r), repeat=q):
        assert o.precision_exacta(o.config(list(c))) * u == pytest.approx(cobertura(conjuntos, c)), c


@pytest.mark.parametrize("semilla,u,r,q", CASOS)
def test_teorema_optimos_iguales(semilla, u, r, q):
    """Teorema 1 y Corolario 2: max_c Acc(c)·|U| = valor óptimo de Cobertura Máxima con q conjuntos distintos.
    Lo comprueban la fuerza bruta y el Algoritmo 1 (backtracking)."""
    conjuntos, o = caso_al_azar(semilla, u, r, q)
    esperado = mejor_cobertura(conjuntos, q)
    assert fuerza_bruta(o).mejor_precision * u == pytest.approx(esperado)
    o2 = desde_cobertura_maxima(conjuntos, u, q)
    assert backtracking(o2).mejor_precision * u == pytest.approx(esperado)


@pytest.mark.parametrize("semilla,u,r,q", CASOS)
def test_si_y_solo_si_para_todo_umbral(semilla, u, r, q):
    """Teorema 1: para todo t, existen q conjuntos que cubren ≥ t  ⟺  existe c con Acc(c) ≥ t/|U|."""
    conjuntos, o = caso_al_azar(semilla, u, r, q)
    precisiones = [o.precision_exacta(o.config(list(c))) for c in itertools.product(range(r), repeat=q)]
    for t in range(u + 1):
        si_cobertura = any(cobertura(conjuntos, J) >= t for J in itertools.combinations(range(r), q))
        si_config = any(a * u >= t - 1e-9 for a in precisiones)
        assert si_cobertura == si_config, t


def test_direccion_inversa_con_repeticiones_se_completa():
    """(⇐) Una configuración que repite un conjunto se completa con conjuntos distintos sin perder cobertura."""
    conjuntos = [{0, 1, 2}, {3}, {4}]
    o = desde_cobertura_maxima(conjuntos, 5, 2)
    assert o.precision_exacta(o.config([0, 0])) * 5 == pytest.approx(3)       # J = {S_1}, |J| = 1 < q
    assert cobertura(conjuntos, (0, 1)) >= 3                                  # J ∪ {S_2}: distintos y ≥ 3


def test_elemento_sin_conjunto_nunca_pasa_y_tamano_de_la_construccion():
    """Elemento que no está en ningún S_j: L_e = ∅. Tamaño: Σ_e |L_e| = q·Σ_j |S_j| (Lema 2)."""
    conjuntos = [{0, 1}, {1, 2}, {2}]
    q = 2
    o = desde_cobertura_maxima(conjuntos, 4, q)
    assert o.literales[3] == ()
    assert all(o.precision_exacta(o.config(list(c))) <= 3 / 4 for c in itertools.product(range(3), repeat=q))
    assert sum(len(L) for L in o.literales) == q * sum(len(s) for s in conjuntos)
    assert (o.m, o.k, o.n) == (q, len(conjuntos), 4)


@pytest.mark.parametrize("q", [0, 4])
def test_q_fuera_de_rango(q):
    with pytest.raises(ValueError):
        desde_cobertura_maxima([{0}, {1}, {2}], 3, q)


def test_ejemplo_del_documento():
    """Sección 4.3: U = {1..5}, S₁ = {1,2,3}, S₂ = {3,4}, S₃ = {4,5}, q = 2 (aquí con índices desde 0)."""
    conjuntos = [{0, 1, 2}, {2, 3}, {3, 4}]
    o = desde_cobertura_maxima(conjuntos, 5, 2)
    assert o.literales[2] == ((0, 0), (0, 1), (1, 0), (1, 1))
    assert o.precision_exacta(o.config([0, 2])) == pytest.approx(1.0)
    assert o.precision_exacta(o.config([0, 0])) == pytest.approx(3 / 5)
    assert fuerza_bruta(desde_cobertura_maxima(conjuntos, 5, 2)).mejor_precision == pytest.approx(1.0)
