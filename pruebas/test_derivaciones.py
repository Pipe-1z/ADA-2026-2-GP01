"""Pruebas de las afirmaciones de docs/derivaciones/algoritmo3_coordenadas.md, recocido_simulado.md y la
sección de UCB1 de algoritmo4_reparto.md. Cada prueba cita el resultado que comprueba."""

import itertools
import random

import pytest

from oraculo_ada.algoritmos import ascenso_coordenadas, backtracking, fuerza_bruta, recocido_simulado
from oraculo_ada.algoritmos.coordenadas import CRITERIOS_PODA, DESEMPATES, PODAS, cota_consultas_coordenadas
from oraculo_ada.algoritmos.reparto import reparto_ucb1
from oraculo_ada.oraculos import OraculoSintetico, generar_conjuntivo, generar_contraejemplo_coordenadas

VARIANTES = list(itertools.product(PODAS, CRITERIOS_PODA, DESEMPATES, (1, 3)))


def acc(o, x):
    return o.precision_exacta(o.config(list(x)))


# ------------------------------------------------- Algoritmo 3: contraejemplo construido (§5)

@pytest.mark.parametrize("m,k,n", [(2, 2, 2), (3, 3, 5), (4, 2, 10), (3, 4, 7)])
def test_contraejemplo_paisaje(m, k, n):
    o = generar_contraejemplo_coordenadas(m, k, n)
    for x in itertools.product(range(k), repeat=m):
        esperado = 1 / n if x[:2] == (0, 0) else 1.0 if x[:2] == (1, 1) else 0.0
        assert acc(o, x) == pytest.approx(esperado), x


@pytest.mark.parametrize("m,k,n", [(2, 2, 2), (3, 3, 5), (4, 2, 10)])
def test_contraejemplo_atrapa_al_algoritmo3_en_toda_variante_y_orden(m, k, n):
    """Teorema 2: desde la inicial por defecto el Algoritmo 3 devuelve 1/n y el óptimo es 1,
    con cualquier poda, criterio, desempate, umbral, orden de ranuras y número de pasadas."""
    assert fuerza_bruta(generar_contraejemplo_coordenadas(m, k, n)).mejor_precision == 1.0
    for orden in itertools.permutations([f"r{p}" for p in range(m)]):
        for poda, criterio, desempate, umbral in VARIANTES:
            o = generar_contraejemplo_coordenadas(m, k, n)
            r = ascenso_coordenadas(o, orden=list(orden), poda=poda, criterio_poda=criterio,
                                    desempate=desempate, umbral_traza=umbral, max_pasadas=5)
            assert r.mejor_precision == pytest.approx(1 / n) and r.convergio and r.pasadas == 1
            # converge en la primera pasada: 1 + m(k − 1) evaluaciones de n consultas
            assert r.evaluaciones == 1 + m * (k - 1) and r.consultas_solicitadas == n * (1 + m * (k - 1))


def test_contraejemplo_respeta_la_monotonia_y_el_backtracking_es_exacto():
    """Las interacciones solo rompen: la cota del Algoritmo 1 sigue siendo admisible."""
    o = generar_contraejemplo_coordenadas(3, 3, 6)
    assert backtracking(o).mejor_precision == 1.0


# ------------------------------------------------- Algoritmo 3: conteo de consultas (§3)

def _temperaturas(t):
    return (0.0, 0.3, 0.7)[:t]


@pytest.mark.parametrize("semilla", range(12))
def test_conteo_de_evaluaciones_entre_las_dos_cotas(semilla):
    """Lema 1: 1 + Σ(k_p − 1) + (|T| − 1) ≤ evaluaciones ≤ 1 + I·Σ(k_p − 1) + (|T| − 1),
    y las consultas solicitadas son exactamente n por evaluación."""
    rng = random.Random(semilla)
    m, k, n, t, I = rng.randint(2, 4), rng.randint(2, 5), rng.randint(5, 30), rng.randint(1, 3), rng.randint(1, 4)
    o = generar_conjuntivo(m, k, n, semilla, interacciones=rng.randint(0, 4), temperaturas=_temperaturas(t))
    poda, criterio, desempate, umbral = rng.choice(VARIANTES)
    r = ascenso_coordenadas(o, max_pasadas=I, poda=poda, criterio_poda=criterio, desempate=desempate,
                            umbral_traza=umbral)
    minimo = 1 + m * (k - 1) + (t - 1)
    assert minimo <= r.evaluaciones <= 1 + I * m * (k - 1) + (t - 1)
    assert r.consultas_solicitadas == n * r.evaluaciones <= cota_consultas_coordenadas([k] * m, n, I, t)
    assert r.consultas_cobradas <= r.consultas_solicitadas


# ------------------------------------------------- Algoritmo 3: lemas de optimalidad local (§4)

@pytest.mark.parametrize("semilla", range(15))
def test_sin_poda_lo_que_converge_es_optimo_local_de_una_ranura(semilla):
    """Lema 2: sin poda, si converge, ningún cambio de una sola ranura mejora."""
    rng = random.Random(semilla)
    m, k = rng.randint(2, 4), rng.randint(2, 4)
    o = generar_conjuntivo(m, k, 40, semilla, interacciones=rng.randint(0, 6), pares_acoplados=rng.randint(0, 1))
    r = ascenso_coordenadas(o, poda="ninguna", max_pasadas=20, probar_temperaturas=False)
    assert r.convergio
    x = [r.mejor_config[p] for p in o.ranuras]
    for p in range(m):
        for a in range(k):
            y = list(x)
            y[p] = a
            assert acc(o, y) <= r.mejor_precision + 1e-12


def _aditivo(m, k, n, semilla):
    """Conjuntivo en que cada instancia depende de una sola ranura: Acc(x) = Σ_p g_p(x_p)."""
    rng = random.Random(semilla)
    rompe = {(p, a): frozenset(f"{p}:{j}" for j in range(3) if rng.random() < 0.5) for p in range(m) for a in range(k)}
    familias = [(f"{rng.randrange(m)}:{rng.randrange(3)}",) for _ in range(n)]
    return OraculoSintetico("conjuntivo", m, k, rompe=rompe, familias_instancia=familias)


@pytest.mark.parametrize("semilla", range(15))
def test_con_ranuras_independientes_una_pasada_basta_y_la_poda_no_estorba(semilla):
    """Teorema 1: con Acc aditiva, al terminar la primera pasada la configuración es óptima
    (con poda permanente incluida) y el algoritmo converge a más tardar en la segunda."""
    rng = random.Random(100 + semilla)
    m, k = rng.randint(2, 4), rng.randint(2, 5)
    optimo = fuerza_bruta(_aditivo(m, k, 60, semilla)).mejor_precision
    for poda, criterio, desempate, umbral in VARIANTES:
        o = _aditivo(m, k, 60, semilla)
        r1 = ascenso_coordenadas(o, max_pasadas=1, poda=poda, criterio_poda=criterio, desempate=desempate,
                                 umbral_traza=umbral, probar_temperaturas=False)
        assert r1.mejor_precision == pytest.approx(optimo)
        r = ascenso_coordenadas(_aditivo(m, k, 60, semilla), max_pasadas=10, poda=poda, criterio_poda=criterio,
                                desempate=desempate, umbral_traza=umbral, probar_temperaturas=False)
        assert r.convergio and r.pasadas <= 2 and r.mejor_precision == pytest.approx(optimo)


# ------------------------------------------------- recocido simulado

@pytest.mark.parametrize("semilla", range(10))
def test_recocido_cuenta_exacta_de_consultas(semilla):
    """T_sol = n·(1 + P) consultas solicitadas; T_cob ≤ n·min(1 + P, |C|)."""
    rng = random.Random(semilla)
    m, k, n, P = rng.randint(2, 4), rng.randint(2, 4), rng.randint(5, 20), rng.randint(0, 120)
    o = generar_conjuntivo(m, k, n, semilla, interacciones=2)
    r = recocido_simulado(o, semilla_busqueda=semilla, tau0=0.05, alfa=0.95, max_propuestas=P)
    assert r.propuestas == P and o.consultas_solicitadas == n * (1 + P)
    assert r.consultas_cobradas == n * r.configuraciones_distintas <= n * min(1 + P, k ** m)


def _aguja(m, k, n, aguja):
    """Disyuntivo: todas las instancias pasan solo con la configuración ``aguja``."""
    return OraculoSintetico("disyuntivo", m, k, literales=[[(0, aguja[0])]] * n,
                            interacciones=[((0, aguja[0]), (p, b), set(range(n)))
                                           for p in range(1, m) for b in range(k) if b != aguja[p]])


def test_recocido_sin_garantia_aguja_fuera_de_lo_visitado():
    """Teorema 3: con P + 1 < |C| hay paisajes en que no encuentra el óptimo."""
    m, k, n, P = 3, 3, 4, 10
    plano = _aguja(m, k, n, (0, 0, 0))
    plano.interacciones.append(((0, 0), (1, 0), frozenset(range(n))))     # sin aguja: todo vale 0
    r = recocido_simulado(plano, semilla_busqueda=7, tau0=0.05, alfa=0.95, max_propuestas=P)
    assert r.mejor_precision == 0.0
    visitadas = {tuple(h["config"][q] for q in plano.ranuras) for h in plano.historial}
    fuera = next(x for x in itertools.product(range(k), repeat=m) if x not in visitadas and x[:2] != (0, 0))
    o = _aguja(m, k, n, fuera)
    assert acc(o, fuera) == 1.0 and fuerza_bruta(_aguja(m, k, n, fuera)).mejor_precision == 1.0
    r2 = recocido_simulado(o, semilla_busqueda=7, tau0=0.05, alfa=0.95, max_propuestas=P)
    assert r2.mejor_precision == 0.0


# ------------------------------------------------- UCB1

@pytest.mark.parametrize("B", [5, 6, 40, 119, 120, 121, 500])
def test_ucb1_usa_exactamente_min_B_Kn_consultas(B):
    o = generar_conjuntivo(3, 3, 20, 4, interacciones=2)
    candidatos = list(o.espacio())[:6]                       # K = 6, K·n = 120
    r = reparto_ucb1(o, candidatos, B, semilla_instancias=1)
    if B < len(candidatos):
        assert not r.factible and o.consultas == 0
    else:
        assert o.consultas == o.consultas_solicitadas == min(B, len(candidatos) * 20)
