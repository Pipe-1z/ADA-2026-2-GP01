"""Casos de control de la guía de la segunda entrega (G1) y entregas por pieza, sin GPU.

Piezas (una variante por algoritmo): Successive Halving + temperatura, coordenadas + recocido simulado,
reparto uniforme + UCB1. Cada control guarda su resultado en ``resultados/control_<x>.json`` (con tiempo y
semilla) y su traza legible en ``logs/control_<x>.log``.

Uso:
    python scripts/controles_g1.py --plan          # escribe el plan (antes de correr; regla 16)
    python scripts/controles_g1.py a b c d e       # corre los controles pedidos (o «todos»)
    python scripts/controles_g1.py entregas        # escribe entregas/*.json (recocido y UCB1 sobre la tabla real)

a) SH sobre las 32.768 configuraciones, n₀ = 1, n = 100: 280.376 consultas (con las dos reglas).
b) SH con temperatura, 98.304 configuraciones: 841.428 con la regla de la guía (piso), 841.628 con la del proyecto.
c) Contraejemplo 2×2 de la búsqueda local desde (A1, B1): se queda en 1 acierto; el recocido sobre el mismo caso.
d) UCB1 frente al reparto uniforme sobre la tabla real del subespacio, varios B y 200 repeticiones.
e) Tiempo de cada pieza en cinco tamaños frente a su T(n).
"""

import argparse
import json
import random
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from oraculo_ada import rutas  # noqa: E402
from oraculo_ada.algoritmos.coordenadas import ascenso_coordenadas, cota_consultas_coordenadas  # noqa: E402
from oraculo_ada.algoritmos.recocido import recocido_simulado  # noqa: E402
from oraculo_ada.algoritmos.reparto import reparto_ucb1, reparto_uniforme  # noqa: E402
from oraculo_ada.algoritmos.successive_halving import costo_sh, costo_sh_impar, successive_halving  # noqa: E402
from oraculo_ada.experimentos.plan import escribir_plan, exigir_plan_en_git  # noqa: E402
from oraculo_ada.logs import Log, log_coordenadas, log_recocido, log_reparto, log_sh  # noqa: E402
from oraculo_ada.oraculos import generar_calibrado, generar_conjuntivo, generar_contraejemplo_coordenadas  # noqa: E402
from oraculo_ada.oraculos.tabla import OraculoTabla  # noqa: E402
from oraculo_ada.registro import cargar_resultado, guardar_resultado  # noqa: E402

NOMBRE_PLAN = "controles_g1_plan"
TEMPERATURAS = (0.0, 0.3, 0.7)
TABLA = "resultados/fase7_tabla_subespacio.json"
RECOCIDO = {"tau0": 0.05, "alfa": 0.95, "max_propuestas": 500}
# Constante de exploración de UCB1, √(c·ln t / n_j). El plan usa c = 2 (Auer et al., 2002). Con otra c
# (--c-ucb1), los controles d y e escriben con sufijo (control_d_c1.json…) y no reemplazan los del plan.
C_UCB1_PLAN = 2
C_UCB1 = C_UCB1_PLAN


def _suf():
    return "" if C_UCB1 == C_UCB1_PLAN else f"_c{C_UCB1:g}".replace(".", "_")


def _extra(nombre):
    return {"c": C_UCB1} if nombre == "ucb1" else {}

PLAN = {
    "descripcion": "Casos de control de la guía de la segunda entrega (G1, una persona) y entregas por pieza; "
                   "plan escrito antes de correr (regla 16)",
    "emparejamiento": {"successive_halving": "temperatura", "coordenadas": "recocido simulado",
                       "reparto_uniforme": "UCB1", "backtracking": "referencia exacta, sin variante"},
    "a": {"oraculo": "generar_calibrado(24, candidato = primer candidato válido de calibracion_sintetico)",
          "espacio": 32768, "n0": 1, "n": 100, "semilla_instancias": 1, "reglas": ["techo", "piso"],
          "esperado": 280376},
    "b": {"oraculo": "el mismo, con temperaturas (0.0, 0.3, 0.7); en el sintético la temperatura no cambia los "
                     "veredictos, así que el control es el conteo",
          "espacio": 98304, "n0": 1, "n": 100, "semilla_instancias": 1,
          "reglas": {"piso": "max(1, ⌊s/2⌋), la de la guía; esperado 841.428",
                     "techo": "⌈s/2⌉, la de todos los resultados guardados del proyecto; esperado 841.628"},
          "formula": "costo_sh_impar: |S| = q·2^K con q impar"},
    "c": {"oraculo": "generar_contraejemplo_coordenadas(m = 2, k = 2, n = 100) (Teorema 5.10)",
          "inicio": "(A1, B1) = (0, 0), la primera opción de cada ranura",
          "coordenadas": "Algoritmo 3 con sus valores por defecto (poda permanente, 3 pasadas), orden de ranuras "
                         "del catálogo",
          "recocido": dict(RECOCIDO, inicio="(A1, B1)", presupuesto=None,
                           por_que="los mismos de la Sección 5.4 y de la tabla real, sin ajuste al caso"),
          "semillas_recocido": "1 a 100", "log": "semilla 1"},
    "d": {"oraculo": f"OraculoTabla({TABLA}): 32 configuraciones, 100 instancias de búsqueda, veredictos de la T4",
          "presupuestos_B": [100, 200, 400, 800, 1600, 3200], "semillas_instancias": "1 a 200",
          "metricas": "probabilidad de elegir una configuración óptima y regret medio en puntos",
          "log": "B = 1600, semilla 1", "nota": "complementa la Tabla 12 (sintético, 100 permutaciones por caso)"},
    "e": {"repeticiones_tiempo": 3, "estadistico": "mediana del tiempo de CPU",
          "sh_temperatura": {"tamanos_S": [6144, 12288, 24576, 49152, 98304],
                             "muestra": "random.Random(1).sample del espacio con temperatura del caso de a/b",
                             "n0": 1, "n": 100, "regla": "piso", "teoria": "Q exacta = costo_sh_impar"},
          "coordenadas_recocido": {"oraculo": "generar_conjuntivo(5, 8, n, 1, familias=14, limpias_por_ranura=0, "
                                              "interacciones=10)",
                                   "tamanos_n": [25, 50, 100, 200, 400], "recocido": dict(RECOCIDO, semilla=1),
                                   "teoria": "Algoritmo 3: Q ≤ n·[1 + I·m(k − 1)] con I = 3; recocido: Q = n·(1 + P)"},
          "uniforme_ucb1": {"oraculo": "el caso de a, K = 128 configuraciones con random.Random(1)", "n": 100,
                            "presupuestos_B": [256, 512, 1024, 2048, 4096], "semilla_instancias": 1,
                            "teoria": "Q = K·⌊B/K⌋ (uniforme) y Q = B (UCB1); CPU de UCB1 Θ(B·K)"}},
    "entregas": {
        "entrega_sh_temperatura": "la configuración de entrega.json: la estrategia de la Fase 7 (filtro por SH, con "
                                  "el paso de temperatura 0,3 y 0,7 medido con el modelo real); sin correr nada",
        "entrega_coordenadas_recocido": dict(RECOCIDO, oraculo=f"OraculoTabla({TABLA})", inicio="por defecto",
                                             semilla_busqueda=1, presupuesto_B=1600, modo="nuevas",
                                             eleccion="la mejor configuración evaluada que devuelve el recocido"),
        "entrega_uniforme_ucb1": {"oraculo": f"OraculoTabla({TABLA})", "B": 1600, "semilla_instancias": 1,
                                  "eleccion": "el brazo que recomienda UCB1 (el más jugado)"},
        "formato": "el de entrega.json: grupo G01, config y semana 16; sin campos extra",
        "advertencia": "se escribe conociendo los resultados agregados de resultados/fase7_variantes.json (recocido "
                       "y UCB1 sobre la misma tabla con B = 700, 1600 y 3200 y semillas 1 a 200); B = 1600 y la "
                       "semilla 1 se fijan aquí sin mirar qué configuración elige cada semilla",
    },
}


def caso_calibrado(temperaturas=(0.0,)):
    c = cargar_resultado("calibracion_sintetico")["datos"]["lista_validos"][0]
    return generar_calibrado(24, candidato=c, temperaturas=temperaturas)


def medir(f):
    t = time.perf_counter()
    r = f()
    return r, time.perf_counter() - t


# ---------------------------------------------------------------- a y b

def control_sh(nombre, temperaturas, esperado_por_regla, traza):
    datos = {"reglas": {}}
    for regla, esperado in esperado_por_regla.items():
        o = caso_calibrado(temperaturas)
        cands = list(o.espacio(con_temperatura=len(temperaturas) > 1))
        res, seg = medir(lambda: successive_halving(o, cands, n0=1, semilla_instancias=1, regla=regla,
                                                    evaluar_ganador=False))
        q = o.consultas_solicitadas
        formula = costo_sh(len(cands), 1, 100, regla)["sin_reutilizar"]
        assert q == formula == esperado, (regla, q, formula, esperado)
        datos["reglas"][regla] = {"espacio": len(cands), "consultas": q, "formula": formula, "esperado": esperado,
                                  "rondas": len(res.rondas), "consultas_nuevas": res.consultas_cobradas,
                                  "segundos": seg, "ganador": res.ganador,
                                  "por_ronda": [[r["candidatos"], r["n_r"]] for r in res.rondas]}
        with Log(f"{nombre}_{regla}", titulo=f"Control {traza}: Successive Halving, regla {regla}", semilla=1,
                 parametros={"espacio": len(cands), "temperaturas": temperaturas, "esperado": esperado}) as log:
            log_sh(log, res, regla=regla, n0=1, n=100)
            log(f"tiempo: {seg:.2f} s")
            log(f"CONTROL: {q} consultas = {esperado} esperadas → OK")
    return datos


def control_a():
    d = control_sh("control_a", (0.0,), {"techo": 280376, "piso": 280376}, "a")
    guardar_resultado("control_a", descripcion="Control a: SH sobre 32.768 configuraciones (n0 = 1, n = 100)",
                      parametros=PLAN["a"], semilla=1, datos=d)
    return d


def control_b():
    d = control_sh("control_b", TEMPERATURAS, {"piso": 841428, "techo": 841628}, "b")
    d["formula_impar"] = {r: costo_sh_impar(98304, 1, 100, r) for r in ("piso", "techo")}
    d["diferencia"] = d["reglas"]["techo"]["consultas"] - d["reglas"]["piso"]["consultas"]
    d["coinciden_con_32768"] = costo_sh(32768, 1, 100, "piso") == costo_sh(32768, 1, 100, "techo")
    guardar_resultado("control_b", descripcion="Control b: SH con temperatura, 98.304 configuraciones",
                      parametros=PLAN["b"], semilla=1, datos=d)
    return d


# ---------------------------------------------------------------- c

def control_c():
    n = 100
    o = generar_contraejemplo_coordenadas(2, 2, n)
    inicio = o.config([0, 0])
    a3, seg_a3 = medir(lambda: ascenso_coordenadas(o, inicio, orden=list(o.ranuras)))
    aciertos = round(a3.mejor_precision * n)
    assert aciertos == 1, aciertos
    with Log("control_c_coordenadas", titulo="Control c: búsqueda local por coordenadas en el contraejemplo 2×2",
             semilla=1, parametros={"caso": "m = 2, k = 2, n = 100; Acc = 1/n en (A1, B1), 1 en (A2, B2), 0 en otro",
                                    "inicio": "(A1, B1)"}) as log:
        log_coordenadas(log, a3, o.ranuras)
        log(f"tiempo: {seg_a3:.4f} s")
        log(f"CONTROL: parte de (A1, B1) y se queda en {aciertos} acierto de {n} → OK")
    corridas = []
    for s in range(1, 101):
        orc = generar_contraejemplo_coordenadas(2, 2, n)
        rc, seg = medir(lambda: recocido_simulado(orc, inicio, semilla_busqueda=s, **RECOCIDO))
        corridas.append({"semilla": s, "aciertos": round(rc.mejor_precision * n), "consultas_nuevas": rc.consultas_cobradas,
                         "propuestas_hasta_el_optimo": next((f["propuesta"] for f in rc.traza
                                                             if f["precision_vecino"] == 1.0), None),
                         "aceptadas_peores": rc.aceptadas_peores, "segundos": seg})
        if s == 1:
            with Log("control_c_recocido", titulo="Control c: recocido simulado en el contraejemplo 2×2", semilla=1,
                     parametros={"inicio": "(A1, B1)", **RECOCIDO}) as log:
                log_recocido(log, rc, orc.ranuras, **RECOCIDO)
                log(f"tiempo: {seg:.4f} s")
    llegan = sum(c["aciertos"] == n for c in corridas)
    d = {"coordenadas": {"config": a3.mejor_config, "aciertos": aciertos, "precision": a3.mejor_precision,
                         "evaluaciones": a3.evaluaciones, "consultas": a3.consultas_solicitadas, "segundos": seg_a3},
         "recocido": {"semillas": len(corridas), "llegan_al_optimo": llegan,
                      "consultas_nuevas_medias": statistics.fmean(c["consultas_nuevas"] for c in corridas),
                      "propuestas_hasta_el_optimo_mediana": statistics.median(
                          c["propuestas_hasta_el_optimo"] for c in corridas if c["propuestas_hasta_el_optimo"]),
                      "segundos_medios": statistics.fmean(c["segundos"] for c in corridas), "corridas": corridas}}
    guardar_resultado("control_c", descripcion="Control c: contraejemplo 2×2 desde (A1, B1), coordenadas y recocido",
                      parametros=PLAN["c"], semilla=1, datos=d)
    return d


# ---------------------------------------------------------------- d

def control_d():
    base = OraculoTabla.desde_archivo(rutas.RAIZ / TABLA)
    cands = list(base.espacio())
    real = [base.evaluar(c, base.instancias).precision for c in cands]
    opt = max(real)
    filas = []
    for B in PLAN["d"]["presupuestos_B"]:
        for nombre, f in (("uniforme", reparto_uniforme), ("ucb1", reparto_ucb1)):
            aciertos, regrets, segs = 0, [], []
            for s in range(1, 201):
                o = OraculoTabla.desde_archivo(rutas.RAIZ / TABLA)
                res, seg = medir(lambda: f(o, cands, B, semilla_instancias=s, **_extra(nombre)))
                p = real[cands.index(res.elegido)]
                aciertos += p == opt
                regrets.append(100 * (opt - p))
                segs.append(seg)
                if B == 1600 and s == 1:
                    with Log(f"control_d_{nombre}{_suf()}", titulo=f"Control d: {nombre} sobre la tabla real del subespacio",
                             semilla=1, parametros={"B": B, "configuraciones": len(cands)}) as log:
                        log_reparto(log, res, cands, base.ranuras, B, precision_real=real)
                        log(f"precisión real de la elegida: {100 * p:.2f} % (óptimo {100 * opt:.2f} %); tiempo {seg:.4f} s")
            filas.append({"B": B, "esquema": nombre, "repeticiones": 200, "prob_optima": aciertos / 200,
                          "regret_medio_puntos": statistics.fmean(regrets), "segundos_medios": statistics.fmean(segs)})
    with Log(f"control_d_resumen{_suf()}", titulo="Control d: UCB1 frente al reparto uniforme (200 repeticiones por B)",
             semilla="1 a 200", parametros={"tabla": TABLA}) as log:
        log(f"{'B':>6} {'esquema':<9} {'P(óptima)':>10} {'regret':>8} {'seg. medios':>12}")
        for f in filas:
            log(f"{f['B']:>6} {f['esquema']:<9} {100 * f['prob_optima']:>9.1f}% {f['regret_medio_puntos']:>8.2f} "
                f"{f['segundos_medios']:>12.5f}")
    d = {"optimo": opt, "filas": filas}
    guardar_resultado(f"control_d{_suf()}", descripcion="Control d: UCB1 frente a reparto uniforme, varios B, 200 repeticiones",
                      parametros=PLAN["d"] if not _suf() else dict(PLAN["d"], c_ucb1=C_UCB1, fuera_del_plan=True), semilla="1 a 200", datos=d)
    return d


# ---------------------------------------------------------------- e

def _mediana_tiempo(f, reps):
    tiempos, r = [], None
    for _ in range(reps):
        r, t = medir(f)
        tiempos.append(t)
    return r, statistics.median(tiempos)


def control_e():
    reps = PLAN["e"]["repeticiones_tiempo"]
    d = {"sh_temperatura": [], "coordenadas": [], "recocido": [], "uniforme": [], "ucb1": []}
    todo = list(caso_calibrado(TEMPERATURAS).espacio(con_temperatura=True))
    for S in PLAN["e"]["sh_temperatura"]["tamanos_S"]:
        cands = random.Random(1).sample(todo, S)
        def correr():
            o = caso_calibrado(TEMPERATURAS)
            successive_halving(o, cands, n0=1, semilla_instancias=1, regla="piso", evaluar_ganador=False)
            return o.consultas_solicitadas
        q, t = _mediana_tiempo(correr, reps)
        teo = costo_sh_impar(S, 1, 100, "piso")["consultas"]
        assert q == teo
        d["sh_temperatura"].append({"S": S, "consultas": q, "teoria": teo, "segundos": t})
    m, k, I = 5, 8, 3
    for n in PLAN["e"]["coordenadas_recocido"]["tamanos_n"]:
        def a3():
            o = generar_conjuntivo(5, 8, n, 1, familias=14, limpias_por_ranura=0, interacciones=10)
            return ascenso_coordenadas(o, probar_temperaturas=False).consultas_solicitadas
        def rc():
            o = generar_conjuntivo(5, 8, n, 1, familias=14, limpias_por_ranura=0, interacciones=10)
            recocido_simulado(o, semilla_busqueda=1, **RECOCIDO)
            return o.consultas_solicitadas
        q3, t3 = _mediana_tiempo(a3, reps)
        cota = cota_consultas_coordenadas([k] * m, n, I)
        assert q3 <= cota
        d["coordenadas"].append({"n": n, "consultas": q3, "cota": cota, "segundos": t3})
        qr, tr = _mediana_tiempo(rc, reps)
        assert qr == n * (1 + RECOCIDO["max_propuestas"])
        d["recocido"].append({"n": n, "consultas": qr, "teoria": n * (1 + RECOCIDO["max_propuestas"]), "segundos": tr})
    base = caso_calibrado()
    K = 128
    cands = random.Random(1).sample(list(base.espacio()), K)
    for B in PLAN["e"]["uniforme_ucb1"]["presupuestos_B"]:
        for nombre, f in (("uniforme", reparto_uniforme), ("ucb1", reparto_ucb1)):
            def correr():
                o = caso_calibrado()
                f(o, cands, B, semilla_instancias=1, **_extra(nombre))
                return o.consultas_solicitadas
            q, t = _mediana_tiempo(correr, reps)
            teo = K * (B // K) if nombre == "uniforme" else B
            assert q == teo, (nombre, B, q, teo)
            d[nombre].append({"B": B, "K": K, "consultas": q, "teoria": teo, "segundos": t})
    with Log(f"control_e{_suf()}", titulo="Control e: tiempo de cada pieza en cinco tamaños frente a T(n)", semilla=1,
             parametros={"repeticiones": reps}) as log:
        for clave, x, teo in (("sh_temperatura", "S", "teoria"), ("coordenadas", "n", "cota"),
                              ("recocido", "n", "teoria"), ("uniforme", "B", "teoria"), ("ucb1", "B", "teoria")):
            log(f"{clave}: {x}, consultas medidas, T teórica, segundos, segundos por cada 10^6 consultas")
            for f in d[clave]:
                log(f"  {f[x]:>7} {f['consultas']:>9} {f[teo]:>9} {f['segundos']:>9.4f} "
                    f"{1e6 * f['segundos'] / f['consultas']:>9.2f}")
    guardar_resultado(f"control_e{_suf()}", descripcion="Control e: tiempo de cada pieza en cinco tamaños",
                      parametros=PLAN["e"] if not _suf() else dict(PLAN["e"], c_ucb1=C_UCB1, fuera_del_plan=True), semilla=1, datos=d)
    return d


# ---------------------------------------------------------------- entregas por pieza

def _escribir_entrega(nombre, config):
    principal = json.loads((rutas.RAIZ / "entrega.json").read_text(encoding="utf-8"))
    contenido = {"grupo": principal["grupo"],
                 "config": {r: int(config[r]) for r in ["rol", "estrategia", "formato", "estilo", "cierre"]}
                 | {"temperatura": float(config["temperatura"])},
                 "semana": principal["semana"]}
    carpeta = rutas.RAIZ / "entregas"
    carpeta.mkdir(exist_ok=True)
    (carpeta / f"{nombre}.json").write_text(json.dumps(contenido, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return contenido


def entregas():
    plan = PLAN["entregas"]
    sh = cargar_resultado("fase7_estrategia")["datos"]
    principal = json.loads((rutas.RAIZ / "entrega.json").read_text(encoding="utf-8"))
    base = OraculoTabla.desde_archivo(rutas.RAIZ / TABLA)
    real = {base.clave(c): base.evaluar(c, base.instancias).precision for c in base.espacio()}

    o = OraculoTabla.desde_archivo(rutas.RAIZ / TABLA)
    p = plan["entrega_coordenadas_recocido"]
    rc, seg_rc = medir(lambda: recocido_simulado(o, semilla_busqueda=p["semilla_busqueda"], tau0=p["tau0"],
                                                 alfa=p["alfa"], max_propuestas=p["max_propuestas"],
                                                 presupuesto=p["presupuesto_B"]))
    with Log("entrega_coordenadas_recocido", titulo="Entrega de la pieza coordenadas + recocido (tabla real)",
             semilla=p["semilla_busqueda"], parametros={k: v for k, v in p.items() if k != "eleccion"}) as log:
        log_recocido(log, rc, o.ranuras, tau0=p["tau0"], alfa=p["alfa"], max_propuestas=p["max_propuestas"])
        log(f"tiempo: {seg_rc:.3f} s; presupuesto agotado: {rc.presupuesto_agotado}")

    o = OraculoTabla.desde_archivo(rutas.RAIZ / TABLA)
    cands = list(o.espacio())
    pu = plan["entrega_uniforme_ucb1"]
    ucb, seg_u = medir(lambda: reparto_ucb1(o, cands, pu["B"], semilla_instancias=pu["semilla_instancias"]))
    with Log("entrega_uniforme_ucb1", titulo="Entrega de la pieza reparto uniforme + UCB1 (tabla real)",
             semilla=pu["semilla_instancias"], parametros={"B": pu["B"]}) as log:
        log_reparto(log, ucb, cands, o.ranuras, pu["B"], precision_real=[real[o.clave(c)] for c in cands])
        log(f"tiempo: {seg_u:.3f} s")

    filas = {
        "entrega_sh_temperatura": {"config": principal["config"], "precision_busqueda": sh["mejor_precision"],
                                   "fuente": "resultados/fase7_estrategia.json", "alcance": "espacio completo"},
        "entrega_coordenadas_recocido": {"config": rc.mejor_config, "precision_busqueda": real[base.clave(rc.mejor_config)],
                                         "fuente": "resultados/entregas_piezas.json", "alcance": "subespacio de 32",
                                         "consultas": rc.consultas_cobradas, "segundos": seg_rc},
        "entrega_uniforme_ucb1": {"config": ucb.elegido, "precision_busqueda": real[base.clave(ucb.elegido)],
                                  "fuente": "resultados/entregas_piezas.json", "alcance": "subespacio de 32",
                                  "consultas": ucb.consultas_cobradas, "segundos": seg_u},
    }
    for nombre, f in filas.items():
        f["archivo"] = f"entregas/{nombre}.json"
        f["contenido"] = _escribir_entrega(nombre, f["config"])
    guardar_resultado("entregas_piezas", descripcion="Entregas por pieza (segunda entrega), sin GPU",
                      parametros=plan, semilla=1, datos=filas)
    escribir_readme_entregas(filas)
    return filas


PIEZAS = {"entrega_sh_temperatura": ("Successive Halving (eliminación sucesiva)", "Temperatura",
                                     "`resultados/fase7_estrategia.json` (Fase 7: filtro por SH y paso de temperatura "
                                     "con 0,3 y 0,7, medidos con el modelo real en la T4)",
                                     "copia la configuración de la Fase 7; no consulta el modelo"),
          "entrega_coordenadas_recocido": ("Búsqueda local por coordenadas", "Recocido simulado",
                                           "`resultados/entregas_piezas.json`, sobre la tabla real `" + TABLA + "`", ""),
          "entrega_uniforme_ucb1": ("Reparto uniforme", "UCB1",
                                    "`resultados/entregas_piezas.json`, sobre la misma tabla", "")}


def escribir_readme_entregas(filas):
    """entregas/README.md, generado desde el resultado (sin números escritos a mano)."""
    def num(x):
        return f"{x:g}".replace(".", ",")
    p = PLAN["entregas"]
    rc, uc = p["entrega_coordenadas_recocido"], p["entrega_uniforme_ucb1"]
    lineas = [
        "# Entregas por pieza (segunda entrega)", "",
        "Archivo generado por `python scripts/controles_g1.py entregas`; no se edita a mano.", "",
        "Un archivo por algoritmo con su variante, con el mismo formato de `entrega.json` (grupo, configuración y "
        "semana, sin campos extra). **El `entrega.json` principal no cambia**: es la mejor configuración encontrada en "
        "el espacio completo y coincide con la de Successive Halving + temperatura.", "",
        "| Archivo | Algoritmo | Variante | Configuración (rol, estrategia, formato, estilo, cierre; temperatura) "
        "| Precisión en búsqueda | Fuente | Alcance | Comando para reproducirla |",
        "|---|---|---|---|---|---|---|---|"]
    for nombre, f in filas.items():
        alg, var, fuente, nota = PIEZAS[nombre]
        c = f["contenido"]["config"]
        conf = "(" + ", ".join(str(c[r]) for r in list(c)[:-1]) + f"; {c['temperatura']:.1f})".replace(".", ",")
        comando = "`python scripts/controles_g1.py entregas`" + (f" ({nota})" if nota else "")
        lineas.append(f"| `{nombre}.json` | {alg} | {var} | {conf} | {num(round(100 * f['precision_busqueda'], 2))} % "
                      f"| {fuente} | {f['alcance'].capitalize()} | {comando} |")
    lineas += ["",
               f"Parámetros fijados antes de correr en `resultados/{NOMBRE_PLAN}.json` (sección `entregas`): recocido "
               f"con τ₀ = {num(rc['tau0'])}, α = {num(rc['alfa'])}, {rc['max_propuestas']} propuestas, inicio por "
               f"defecto, semilla {rc['semilla_busqueda']} y B = {rc['presupuesto_B']}; UCB1 con B = {uc['B']} y "
               f"semilla {uc['semilla_instancias']} para el orden de las instancias. Las precisiones del subespacio "
               "se calculan con la tabla de veredictos medidos con el modelo real en la T4 y no se comparan con la del "
               "espacio completo, porque el subespacio no contiene esa configuración. Las trazas están en "
               "`logs/entrega_coordenadas_recocido.log`, `logs/entrega_uniforme_ucb1.log` y `logs/fase7_estrategia.log`.",
               "", "`pruebas/test_entregas_piezas.py` comprueba que cada archivo tiene el formato de `entrega.json` y "
               "coincide con su resultado."]
    (rutas.RAIZ / "entregas" / "README.md").write_text(chr(10).join(lineas) + chr(10), encoding="utf-8")


CONTROLES = {"a": control_a, "b": control_b, "c": control_c, "d": control_d, "e": control_e, "entregas": entregas}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("controles", nargs="*", help="a b c d e entregas, o «todos»")
    ap.add_argument("--plan", action="store_true", help="escribir el plan y salir")
    ap.add_argument("--c-ucb1", type=float, default=C_UCB1_PLAN,
                    help="constante de exploración de UCB1 (plan: 2); con otra, d y e escriben con sufijo")
    args = ap.parse_args(argv)
    if args.plan:
        print("plan escrito en", escribir_plan(NOMBRE_PLAN, PLAN))
        return
    pedidos = list(CONTROLES) if args.controles in ([], ["todos"]) else args.controles
    global C_UCB1
    C_UCB1 = int(args.c_ucb1) if args.c_ucb1 == int(args.c_ucb1) else args.c_ucb1
    if C_UCB1 <= 0:
        raise SystemExit("--c-ucb1 debe ser positiva")
    if _suf():
        if "entregas" in pedidos:
            raise SystemExit("las entregas usan el plan (c = 2); para probar otra c use scripts/correr_con_datos.py")
        print(f"AVISO: c = {C_UCB1} no es la del plan (c = {C_UCB1_PLAN}); d y e se guardan con sufijo {_suf()}")
    plan, traza = exigir_plan_en_git(NOMBRE_PLAN)
    if plan["a"] != json.loads(json.dumps(PLAN["a"])):
        raise SystemExit("el plan guardado no coincide con el del código")
    for c in pedidos:
        t = time.perf_counter()
        d = CONTROLES[c]()
        print(f"control {c}: listo en {time.perf_counter() - t:.1f} s → logs/ y resultados/")
        if c == "a":
            print("  consultas:", {r: x["consultas"] for r, x in d["reglas"].items()}, "(esperado 280376)")
        if c == "b":
            print("  consultas:", {r: x["consultas"] for r, x in d["reglas"].items()},
                  "(guía: piso = 841428; proyecto: techo = 841628)")
        if c == "c":
            print(f"  coordenadas desde (A1, B1): {d['coordenadas']['aciertos']} acierto; recocido llega al óptimo en "
                  f"{d['recocido']['llegan_al_optimo']} de {d['recocido']['semillas']} semillas")
        if c == "d":
            for f in d["filas"]:
                print(f"  B = {f['B']:>5} {f['esquema']:<9} P(óptima) = {100 * f['prob_optima']:5.1f} %  "
                      f"regret medio = {f['regret_medio_puntos']:.2f} puntos")
        if c == "e":
            for pieza, filas in d.items():
                x = "S" if "S" in filas[0] else ("n" if "n" in filas[0] else "B")
                teo = "cota" if "cota" in filas[0] else "teoria"
                print(f"  {pieza}: " + "; ".join(f"{x} = {f[x]}: {f['consultas']} consultas "
                                                 f"({'≤' if teo == 'cota' else '='} {f[teo]}), {f['segundos']:.3f} s"
                                                 for f in filas))
        if c == "entregas":
            for nombre, f in d.items():
                print(f"  {f['archivo']}: {f['contenido']['config']} → {100 * f['precision_busqueda']:.0f} % ({f['alcance']})")


if __name__ == "__main__":
    main()
