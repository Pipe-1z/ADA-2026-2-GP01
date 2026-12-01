"""Variantes sobre el oráculo de tabla con datos reales (Fase 7 d): sin GPU y sin consultas nuevas.

    python scripts/fase7_variantes.py --plan      # resultados/fase7_variantes_plan.json (commit antes de correr)
    python scripts/fase7_variantes.py --correr    # necesita resultados/fase7_tabla_subespacio.json

Escribe resultados/fase7_variantes.json y resultados/fase7_variantes.md.
"""

import argparse
import random
import statistics

from oraculo_ada import rutas
from oraculo_ada.algoritmos import ascenso_coordenadas, backtracking, fuerza_bruta, recocido_simulado
from oraculo_ada.algoritmos.coordenadas import HIPOTESIS_PRIMERA_ENTREGA, reinicios
from oraculo_ada.algoritmos.reparto import reparto_sh, reparto_ucb1, reparto_uniforme
from oraculo_ada.experimentos.plan import escribir_plan, exigir_plan_en_git
from oraculo_ada.oraculos.tabla import OraculoTabla
from oraculo_ada.registro import cargar_resultado, guardar_resultado

NOMBRE_PLAN = "fase7_variantes_plan"
TABLA = "fase7_tabla_subespacio"
PLAN = {
    "descripcion": "Variantes (recocido simulado, backtracking y UCB1) sobre la tabla real del subespacio de (d)",
    "advertencia": "este plan se escribió conociendo las 32 precisiones agregadas de (d) "
                   "(resultados/fase7_subespacio.json), pero antes de correr el recocido, los reinicios y el "
                   "backtracking sobre la tabla; los parámetros no se ajustaron con esos datos (valores fijados de "
                   "una vez, sin barrido) y no se cambiarán al ver los resultados",
    "alcance": "32 configuraciones a temperatura 0,0: los resultados describen este subespacio y no eligen entrega.json",
    "consultas_nuevas": 0,
    "conteo": "cada corrida usa un oráculo de tabla con caché propio vacío; las consultas son las que habría costado",
    "semillas": "1 a 200 (repeticiones de los métodos con azar)",
    "presupuestos_B": [700, 1600, 3200],
    "por_que_700": "es lo que gastó el Algoritmo 3 original en el mismo subespacio",
    "metodos": {
        "algoritmo3": "el original (poda permanente, hipótesis de la primera entrega), inicio por defecto; determinista",
        "algoritmo3_sin_poda": "igual con poda='ninguna'; determinista",
        "algoritmo3_poda_instancias": "igual con criterio_poda='instancias'; determinista",
        "reinicios": "hasta 50 inicios (el primero por defecto) del Algoritmo 3 original",
        "reinicios_sin_poda": "lo mismo con poda='ninguna'",
        "recocido": {"tau0": 0.05, "alfa": 0.95, "max_propuestas": 500, "inicio": "por defecto",
                     "vecindario": "cambiar una ranura al azar"},
        "recocido_inicio_azar": "igual con configuración inicial al azar (semilla 'inicio|s')",
        "azar": "configuraciones completas al azar sin repetir (control)",
        "uniforme": "reparto uniforme", "successive_halving": "SH con el mayor n0 que cabe en B",
        "ucb1": "UCB1, recomienda el más jugado",
    },
    "backtracking": {
        "cota": "fracción de instancias que pasan con alguna extensión (oraculos/tabla.py): admisible, pero exige "
                "conocer la tabla; se compara con el peor caso, no con las heurísticas",
        "ordenes_de_hijos": ["indice", "cota"],
        "temperatura_como_ranura": "se corre si la tabla trae más de una temperatura; con temperatura 0,0 sola, "
                                   "|T| = 1 y equivale al backtracking sobre C",
    },
    "metricas": "probabilidad de elegir una óptima, regret medio (Acc* − Acc del elegido; sin elegido, Acc*), "
                "consultas medias y configuraciones evaluadas",
}
REPETICIONES = 200
RECOCIDO = {k: PLAN["metodos"]["recocido"][k] for k in ("tau0", "alfa", "max_propuestas")}


def azar(o, B, s):
    rng, mejor = random.Random(s), (None, None)
    configs = list(o.espacio())
    with o.presupuesto(B):
        for c in rng.sample(configs, min(B // o.n, len(configs))):
            p = o.evaluar(c).precision
            if mejor[1] is None or p > mejor[1]:
                mejor = (c, p)
    return mejor[0]


def inicio_azar(o, s):
    rng = random.Random(f"inicio|{s}")
    return o.config([rng.choice(o.opciones[r]) for r in o.ranuras], temperatura=o.temperaturas[0])


def alg3(**k):
    return lambda o, B, s: ascenso_coordenadas(o, hipotesis=HIPOTESIS_PRIMERA_ENTREGA, presupuesto=B, **k).mejor_config


def con_reinicios(**k):
    return lambda o, B, s: reinicios(o, 50, s, hipotesis=HIPOTESIS_PRIMERA_ENTREGA, presupuesto=B, **k).mejor_config


def reparto(f):
    return lambda o, B, s: f(o, list(o.espacio()), B, semilla_instancias=s).elegido


DETERMINISTAS = {"algoritmo3": alg3(), "algoritmo3_sin_poda": alg3(poda="ninguna"),
                 "algoritmo3_poda_instancias": alg3(criterio_poda="instancias")}
CON_AZAR = {
    "reinicios": con_reinicios(), "reinicios_sin_poda": con_reinicios(poda="ninguna"),
    "recocido": lambda o, B, s: recocido_simulado(o, semilla_busqueda=s, presupuesto=B, **RECOCIDO).mejor_config,
    "recocido_inicio_azar": lambda o, B, s: recocido_simulado(o, inicio_azar(o, s), semilla_busqueda=s, presupuesto=B,
                                                              **RECOCIDO).mejor_config,
    "azar": azar, "uniforme": reparto(reparto_uniforme), "successive_halving": reparto(reparto_sh),
    "ucb1": reparto(reparto_ucb1),
}


def correr(tabla, plan, trazabilidad, repeticiones=REPETICIONES):
    base = OraculoTabla(tabla)
    optimo, optimas = base.optimo_exacto()
    metodos = {}
    for nombre, f in {**DETERMINISTAS, **CON_AZAR}.items():
        for B in plan["presupuestos_B"]:
            regrets, consultas = [], []
            for s in range(1, 2 if nombre in DETERMINISTAS else repeticiones + 1):
                o = OraculoTabla(tabla)
                c = f(o, B, s)
                assert o.consultas <= B, (nombre, B, o.consultas)
                regrets.append(optimo - (o.precision_exacta(c) if c else 0.0))
                consultas.append(o.consultas)
            metodos[f"{nombre}|B={B}"] = {
                "metodo": nombre, "B": B, "repeticiones": len(regrets), "regret_medio": statistics.fmean(regrets),
                "prob_elegir_mejor": sum(r < 1e-12 for r in regrets) / len(regrets),
                "precision_media": optimo - statistics.fmean(regrets), "consultas_medias": statistics.fmean(consultas)}
    o = OraculoTabla(tabla)
    camino = ascenso_coordenadas(o, hipotesis=HIPOTESIS_PRIMERA_ENTREGA)
    exactos = {"fuerza_bruta": {"consultas": fuerza_bruta(OraculoTabla(tabla)).consultas_cobradas, "precision": optimo}}
    for como_ranura in ([False, True] if len(tabla["temperaturas"]) > 1 else [False]):
        for orden in plan["backtracking"]["ordenes_de_hijos"]:
            t = OraculoTabla(tabla, temperatura_como_ranura=como_ranura)
            b = backtracking(t, orden_hijos=orden)
            assert abs(b.mejor_precision - t.optimo_exacto()[0]) < 1e-12
            exactos[f"backtracking|{orden}|{'C×T' if como_ranura else 'C'}"] = {
                "precision": b.mejor_precision, "config": b.mejor_config, **b.resumen()}
    datos = {**trazabilidad, "optimo": optimo, "optimas": optimas, "heuristicas": metodos, "exactos": exactos,
             "camino_algoritmo3": {"orden": camino.orden, "movimientos": camino.movimientos,
                                   "descartadas": {r: {str(k): v for k, v in d.items()}
                                                   for r, d in camino.descartadas.items()},
                                   "registro": camino.registro, "pasadas": camino.pasadas,
                                   "convergio": camino.convergio, "final": camino.mejor_config,
                                   "precision": camino.mejor_precision},
             "cotas_raiz": base.cota_superior(())}
    return datos


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", action="store_true")
    ap.add_argument("--correr", action="store_true")
    args = ap.parse_args()
    if args.plan:
        print("plan escrito en", escribir_plan(NOMBRE_PLAN, PLAN))
    if args.correr:
        plan, trazabilidad = exigir_plan_en_git(NOMBRE_PLAN)
        datos = correr(cargar_resultado(TABLA)["datos"], plan, trazabilidad)
        guardar_resultado("fase7_variantes", descripcion=PLAN["descripcion"], parametros=plan["metodos"],
                          semilla=plan["semillas"], datos=datos)
        filas = ["| Método | B | Consultas medias | Precisión media | Regret medio | Prob. de elegir una óptima |",
                 "|---|---|---|---|---|---|"]
        filas += [f"| {v['metodo']} | {v['B']} | {v['consultas_medias']:.0f} | {v['precision_media']:.2%} | "
                  f"{v['regret_medio']:.2%} | {v['prob_elegir_mejor']:.0%} |" for v in datos["heuristicas"].values()]
        (rutas.dir_resultados() / "fase7_variantes.md").write_text("\n".join(filas) + "\n", encoding="utf-8")
        print("\n".join(filas))
