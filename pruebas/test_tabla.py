"""Oráculo de tabla, recocido simulado, backtracking con temperatura como ranura y análisis de (d)."""

import itertools
import random

import pytest

from oraculo_ada import rutas
from oraculo_ada.algoritmos import backtracking, fuerza_bruta, recocido_simulado
from oraculo_ada.analisis import subespacio_real as analisis
from oraculo_ada.oraculos.tabla import RANURA_TEMPERATURA, OraculoTabla

RANURAS = ["rol", "estrategia", "formato", "estilo", "cierre"]
PARAMETROS = {"tau0": 0.05, "alfa": 0.95, "max_propuestas": 60}


def tabla_al_azar(semilla, temperaturas=(0.0,), n=30):
    rng = random.Random(semilla)
    opciones = {r: sorted(rng.sample(range(8), 2)) for r in RANURAS}
    ids = [f"i{j}" for j in range(n)]
    fallos = {}
    for combo in itertools.product(*opciones.values(), temperaturas):
        p = rng.uniform(0.5, 1)
        fallos[",".join(map(str, combo))] = {i: "letters:x" for i in ids if rng.random() < p}
    return {"opciones": opciones, "temperaturas": list(temperaturas), "ids": ids, "fallos": fallos}


def test_tabla_responde_y_cuenta_como_un_cache_vacio():
    t = tabla_al_azar(1)
    o = OraculoTabla(t)
    c = next(o.espacio())
    fallos = t["fallos"][",".join(map(str, o.clave(c)))]
    r = o.evaluar(c, o.instancias[:10])
    assert r.consultas_nuevas == 10 and {x["id"] for x in r.trazas} == {i for i in fallos if int(i[1:]) < 10}
    assert o.evaluar(c).consultas_nuevas == 20 and o.evaluar(c).consultas_nuevas == 0
    assert o.precision_exacta(c) == pytest.approx(o.evaluar(c).precision)
    with pytest.raises(ValueError):
        o.evaluar(dict(c, temperatura=0.3))


def test_tabla_incompleta_o_con_ids_ajenos_se_rechaza():
    t = tabla_al_azar(1)
    t["fallos"].pop(next(iter(t["fallos"])))
    with pytest.raises(ValueError, match="31 configuraciones"):
        OraculoTabla(t)
    t = tabla_al_azar(1)
    t["fallos"][next(iter(t["fallos"]))]["otro"] = "x"
    with pytest.raises(ValueError, match="desconocidas"):
        OraculoTabla(t)


@pytest.mark.parametrize("semilla", range(5))
@pytest.mark.parametrize("temperaturas", [(0.0,), (0.0, 0.3, 0.7)])
def test_backtracking_sobre_la_tabla_es_exacto_y_la_cota_admisible(semilla, temperaturas):
    t = tabla_al_azar(semilla, temperaturas)
    extendido = len(temperaturas) > 1
    o = OraculoTabla(t, temperatura_como_ranura=extendido)
    tamano = 32 * len(temperaturas)
    assert len(list(o.espacio())) == tamano and (o.ranuras[-1] == RANURA_TEMPERATURA) == extendido
    for c in o.espacio():
        completa = tuple(c[r] for r in o.ranuras)
        for d in range(o.m + 1):
            assert o.cota_superior(completa[:d]) >= o.precision_exacta(c) - 1e-12
        assert o.cota_superior(completa) == pytest.approx(o.precision_exacta(c))
    exacto = fuerza_bruta(OraculoTabla(t, temperatura_como_ranura=extendido))
    assert exacto.consultas_cobradas == tamano * 30
    for orden in ("indice", "cota"):
        b = backtracking(OraculoTabla(t, temperatura_como_ranura=extendido), orden_hijos=orden)
        assert b.mejor_precision == pytest.approx(exacto.mejor_precision) and b.consultas_cobradas <= tamano * 30
    sin_poda = backtracking(OraculoTabla(t, temperatura_como_ranura=extendido), podar=False)
    assert sin_poda.hojas_evaluadas == tamano


# ---------------------------------------------------------------- recocido simulado

def test_recocido_reproducible_y_sin_superar_B():
    t = tabla_al_azar(3)
    a, b = (recocido_simulado(OraculoTabla(t), semilla_busqueda=7, **PARAMETROS) for _ in range(2))
    assert a == b and a.propuestas == 60 and a.consultas_cobradas == 30 * a.configuraciones_distintas
    for B in (0, 29, 30, 31, 100, 300, 960, 5000):
        o = OraculoTabla(t)
        r = recocido_simulado(o, semilla_busqueda=7, presupuesto=B, **PARAMETROS)
        assert o.consultas <= B
        if B < 30:
            assert r.presupuesto_agotado and r.mejor_config is None and o.evaluaciones == 0
        else:
            assert o.precision_exacta(r.mejor_config) == pytest.approx(r.mejor_precision)
        if B >= 960:
            assert (r.mejor_config, r.presupuesto_agotado) == (a.mejor_config, False)


def test_recocido_frio_es_ascenso_y_caliente_acepta_peores():
    t = tabla_al_azar(4)
    frio = recocido_simulado(OraculoTabla(t), semilla_busqueda=1, tau0=1e-9, alfa=1.0, max_propuestas=80)
    assert frio.aceptadas_peores == 0 and frio.trayectoria == sorted(frio.trayectoria)
    caliente = recocido_simulado(OraculoTabla(t), semilla_busqueda=1, tau0=1e9, alfa=1.0, max_propuestas=80)
    assert caliente.aceptadas == caliente.propuestas == 80 and caliente.aceptadas_peores > 0
    with pytest.raises(ValueError):
        recocido_simulado(OraculoTabla(t), semilla_busqueda=1, tau0=0, alfa=0.9, max_propuestas=5)


def test_variantes_corre_de_principio_a_fin_sobre_una_tabla(monkeypatch):
    monkeypatch.syspath_prepend(str(rutas.RAIZ / "scripts"))
    import fase7_variantes as v

    plan = dict(v.PLAN, presupuestos_B=[210, 960])
    datos = v.correr(tabla_al_azar(5, (0.0, 0.3)), plan, {}, repeticiones=3)
    assert len(datos["heuristicas"]) == 2 * 11
    assert {k.split("|")[-1] for k in datos["exactos"] if k != "fuerza_bruta"} == {"C", "C×T"}


# ---------------------------------------------------------------- análisis de (d)

def test_analisis_optimos_locales_y_poda():
    acc = {x: 0.1 for x in itertools.product((0, 1), repeat=2)}
    acc.update({(0, 0): 0.2, (1, 1): 0.3})
    assert analisis.optimos_locales(acc) == [(0, 0), (1, 1)]
    assert analisis.coordenadas_sin_poda(acc, (0, 0), (0, 1)) == ((0, 0), 3)
    acc = {(0, 0): 0.1, (1, 0): 0.05, (0, 1): 0.2, (1, 1): 0.3}      # podar la ranura 0 impide llegar a (1, 1)
    assert analisis.coordenadas_sin_poda(acc, (0, 0), (0, 1))[0] == (1, 1)
    finales = {(f, bool(podas)) for f, _, podas, _ in analisis.coordenadas_todas_las_podas(acc, (0, 0), (0, 1))}
    assert ((0, 1), True) in finales and ((0, 1), False) not in finales and ((1, 1), False) in finales


def test_efectos_de_un_modelo_aditivo_no_tienen_interaccion():
    acc = {x: 0.1 + 0.05 * x[0] - 0.02 * x[1] for x in itertools.product((0, 1), repeat=3)}
    principal, inter = analisis.efectos(acc, 3)
    assert [principal[i] for i in range(3)] == pytest.approx([5, -2, 0])
    assert all(abs(v["interaccion"]) < 1e-9 for v in inter.values())


# ---------------------------------------------------------------- nivel (a): sintético

def test_variantes_sinteticas_temperatura_como_ranura(monkeypatch):
    monkeypatch.syspath_prepend(str(rutas.RAIZ / "scripts"))
    import fase7_variantes_sinteticas as v

    for k, n, T in ((2, 5, 1), (3, 4, 3), (2, 3, 2)):
        o = v.peor_caso(3, k, n, T)
        b = backtracking(o)
        assert b.hojas_evaluadas == T * k ** 3 and b.consultas_cobradas == n * T * k ** 3
        assert b.cotas_calculadas == sum(k ** d for d in range(4))
    base = v.generar_disyuntivo(4, 3, 30, 2, interacciones=3, ranuras=["a", "b", "c", v.T])
    sub = v.con_temperatura(base, 2)
    assert backtracking(sub).mejor_precision == pytest.approx(fuerza_bruta(v.con_temperatura(base, 2)).mejor_precision)
    assert {c[v.T] for c in sub.espacio()} == {0, 1}


def test_temperatura_con_mas_niveles_que_opciones_se_rechaza(monkeypatch):
    monkeypatch.syspath_prepend(str(rutas.RAIZ / "scripts"))
    import fase7_variantes_sinteticas as v

    with pytest.raises(ValueError, match="supera"):
        v.peor_caso(3, 2, 5, 3)
    for dim, d in v.PLAN["temperatura_como_ranura"]["peor_caso"]["dimensiones"].items():
        for valor in d["valores"]:
            k, T = d.get("k", valor if dim == "k" else None), d.get("T", valor if dim == "T" else None)
            assert T <= k, (dim, valor)
