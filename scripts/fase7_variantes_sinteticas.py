"""Variantes, nivel (a): oráculo sintético, sin GPU (Fase 7).

Asignación (una variante por algoritmo): backtracking + temperatura como sexta ranura,
coordenadas + recocido simulado, reparto/SH + UCB1 (UCB1 ya se corrió en las Fases 5 y 6 y aquí
solo se cita).

    python scripts/fase7_variantes_sinteticas.py --plan       # commit del plan antes de correr
    python scripts/fase7_variantes_sinteticas.py --correr
    python scripts/fase7_variantes_sinteticas.py --figuras

Escribe resultados/fase7_variantes_sinteticas.json, .md y figuras/fase7_*.png. El tiempo es de
CPU con el oráculo sintético, no de GPU.
"""

import argparse
import math
import statistics
import time

from oraculo_ada import rutas
from oraculo_ada.algoritmos import ascenso_coordenadas, backtracking, fuerza_bruta, recocido_simulado
from oraculo_ada.algoritmos.coordenadas import reinicios
from oraculo_ada.analisis.ajuste import ajustar_combinacion, ajustar_constante, pendiente_loglog
from oraculo_ada.experimentos.casos import RANURAS, ROTULOS, VARIANTES, casos_de
from oraculo_ada.experimentos.plan import escribir_plan, exigir_plan_en_git
from oraculo_ada.oraculos import generar_conjuntivo, generar_disyuntivo, generar_peor_caso_backtracking
from oraculo_ada.oraculos.subespacio import OraculoSubespacio
from oraculo_ada.registro import cargar_resultado, guardar_resultado

NOMBRE_PLAN = "fase7_variantes_sinteticas_plan_2"
T = "nivel_temperatura"
PLAN = {
    "descripcion": "Variantes en el oráculo sintético (nivel a): backtracking con la temperatura como sexta ranura "
                   "y recocido simulado frente al Algoritmo 3; plan escrito antes de correr",
    "temperatura_como_ranura": {
        "modelo": "la temperatura es una ranura más con |T| niveles: C' = C × T, |C'| = |T|·Π k_p. Se genera un "
                  "sintético con m + 1 ranuras de k opciones y la última (nivel_temperatura) se restringe a sus "
                  "|T| primeras opciones; la cota del sintético sobre el espacio completo es admisible en el "
                  "restringido (es una cota sobre un conjunto mayor)",
        "teoria": "peor caso: hojas = |T|·k^m, Q = n·|T|·k^m, cotas K = Σ_{d=0}^{m} k^d (nodos internos del árbol "
                  "de m + 1 niveles, sin la última capa); con |T| = 3 y k = 8, m = 5: |C'| = 98.304",
        "peor_caso": {"generador": "generar_peor_caso_backtracking(m + 1, k, n) restringido a |T| niveles",
                      "m": 5, "dimensiones": {"k": {"valores": [3, 4, 5, 6, 7], "n": 20, "T": 3},
                                              "n": {"valores": [10, 20, 40, 80, 160], "k": 3, "T": 3},
                                              "T": {"valores": [1, 2, 3, 4, 5, 6], "k": 6, "n": 20}},
                      "repeticiones_cpu": 3},
        "tipico": {"generador": "generar_disyuntivo(6, 4, 50, s, interacciones=10), última ranura restringida",
                   "T": [1, 2, 3], "semillas": "1 a 30",
                   "comparacion": "óptimo del backtracking = óptimo de la fuerza bruta en el mismo espacio; "
                                  "fracción de hojas y de consultas frente al peor caso"},
    },
    "recocido": {
        "parametros": {"tau0": 0.05, "alfa": 0.95, "max_propuestas": 500, "vecindario": "una ranura al azar"},
        "por_que": "los mismos del nivel (b) (resultados/fase7_variantes_plan.json), sin ajuste",
        "calidad": {"variantes": list(VARIANTES), "presupuestos_B": [2000, 5000, 10000],
                    "semillas_por_caso": "1 a 5 (recocido y reinicios); el Algoritmo 3 es determinista",
                    "metodos": ["algoritmo3", "algoritmo3_sin_poda", "reinicios (hasta 50 inicios)", "recocido",
                                "recocido_inicio_azar"],
                    "metricas": "regret medio (Acc* − Acc del elegido, Acc* por fuerza bruta), probabilidad de "
                                "elegir una óptima, consultas medias"},
        "costo": {"teoria": "Q ≤ n·min(1 + P, |C|) consultas nuevas (P propuestas; cada configuración se cobra "
                            "una vez por el caché); tiempo de CPU ≈ a·(evaluaciones) + b·Q",
                  "dimension_P": {"valores": [25, 50, 100, 200, 400], "caso": "calibrado_24, caso 1", "n": 100},
                  "dimension_n": {"valores": [25, 50, 100, 200, 400], "P": 100,
                                  "caso": "generar_conjuntivo(5, 8, n, 1, familias=14, limpias_por_ranura=0, "
                                          "interacciones=10)"},
                  "semillas": "1 a 10"},
    },
    "reemplaza_a": "resultados/fase7_variantes_sinteticas_plan.json (commit 9ab2742). Único cambio: en el peor caso "
                   "con la temperatura como ranura, k = 2 a 6 pasa a k = 3 a 7, porque con k = 2 la ranura de "
                   "temperatura (que tiene k opciones en el generador) no admite |T| = 3 niveles. El plan anterior "
                   "falló en ese punto antes de producir ningún resultado",
    "ucb1": "sin corridas nuevas: Fase 5 (resultados/fase5_reparto.json, figuras/fase5_reparto_*.png) y Fase 6 "
            "(resultados/fase6_validacion.json, figuras/fase6_ucb1.png)",
}


def con_temperatura(base, T):
    """Restringe la última ranura (nivel de temperatura) a sus T primeras opciones."""
    if T > len(base.opciones[base.ranuras[-1]]):
        raise ValueError(f"|T| = {T} supera las {len(base.opciones[base.ranuras[-1]])} opciones de la ranura de temperatura")
    return OraculoSubespacio(base, {r: (range(T) if r == base.ranuras[-1] else base.opciones[r]) for r in base.ranuras})


def peor_caso(m, k, n, T):
    return con_temperatura(generar_peor_caso_backtracking(m + 1, k, n, ranuras=RANURAS[:m] + [T]), T)


def experimento_temperatura(plan):
    pc = plan["temperatura_como_ranura"]["peor_caso"]
    m, filas = pc["m"], []
    for dim, d in pc["dimensiones"].items():
        for v in d["valores"]:
            k, n, Tn = d.get("k", v if dim == "k" else None), d.get("n", v if dim == "n" else None), \
                d.get("T", v if dim == "T" else None)
            cpus, b = [], None
            for _ in range(pc["repeticiones_cpu"]):
                o = peor_caso(m, k, n, Tn)                       # oráculo nuevo: caché vacío
                t0 = time.process_time()
                b = backtracking(o)
                cpus.append(time.process_time() - t0)
            teor_Q, teor_K = n * Tn * k ** m, sum(k ** d for d in range(m + 1))
            filas.append({"dimension": dim, "k": k, "n": n, "T": Tn, "tamano_C_prima": Tn * k ** m,
                          "Q": b.consultas_cobradas, "Q_teorico": teor_Q, "hojas": b.hojas_evaluadas,
                          "K": b.cotas_calculadas, "K_teorico": teor_K, "cpu": cpus,
                          "cociente_Q": b.consultas_cobradas / teor_Q})
    tip = plan["temperatura_como_ranura"]["tipico"]
    tipico = []
    for Tn in tip["T"]:
        for s in range(1, 31):
            base = lambda: generar_disyuntivo(6, 4, 50, s, interacciones=10, ranuras=RANURAS + [T])
            o = con_temperatura(base(), Tn)
            b = backtracking(o)
            fb = fuerza_bruta(con_temperatura(base(), Tn))
            tipico.append({"T": Tn, "semilla": s, "optimo_backtracking": b.mejor_precision,
                           "optimo_fuerza_bruta": fb.mejor_precision, "hojas": b.hojas_evaluadas,
                           "hojas_peor_caso": Tn * 4 ** 5, "Q": b.consultas_cobradas,
                           "Q_peor_caso": 50 * Tn * 4 ** 5, "cotas": b.cotas_calculadas})
    return {"peor_caso": filas, "tipico": tipico}


def experimento_recocido(plan):
    r = plan["recocido"]
    par = {k: r["parametros"][k] for k in ("tau0", "alfa", "max_propuestas")}
    filas = []
    for var in r["calidad"]["variantes"]:
        for caso, generar, _ in casos_de(VARIANTES[var]):
            optimo = generar().optimo_exacto()[0]
            for B in r["calidad"]["presupuestos_B"]:
                def correr(nombre, f, semillas):
                    for s in semillas:
                        o = generar()
                        c = f(o, s)
                        assert o.consultas <= B
                        filas.append({"variante": var, "caso": caso, "B": B, "metodo": nombre, "semilla": s,
                                      "regret": optimo - (o.precision_exacta(c) if c else 0.0), "consultas": o.consultas})
                correr("algoritmo3", lambda o, s: ascenso_coordenadas(o, presupuesto=B).mejor_config, [1])
                correr("algoritmo3_sin_poda", lambda o, s: ascenso_coordenadas(o, poda="ninguna", presupuesto=B).mejor_config, [1])
                correr("reinicios", lambda o, s: reinicios(o, 50, s, presupuesto=B).mejor_config, range(1, 6))
                correr("recocido", lambda o, s: recocido_simulado(o, semilla_busqueda=s, presupuesto=B, **par).mejor_config,
                       range(1, 6))
                correr("recocido_inicio_azar", lambda o, s: recocido_simulado(
                    o, inicio_azar(o, s), semilla_busqueda=s, presupuesto=B, **par).mejor_config, range(1, 6))
    resumen = {}
    for f in filas:
        resumen.setdefault((f["variante"], f["B"], f["metodo"]), []).append(f)
    tabla = [{"variante": v, "B": B, "metodo": m, "corridas": len(fs),
              "regret_medio": statistics.fmean(x["regret"] for x in fs),
              "prob_elegir_mejor": sum(x["regret"] < 1e-12 for x in fs) / len(fs),
              "consultas_medias": statistics.fmean(x["consultas"] for x in fs)} for (v, B, m), fs in resumen.items()]
    costo = []
    c = r["costo"]
    _, gen_cal, _ = casos_de(VARIANTES["calibrado_24"])[0]
    for dim, d in (("P", c["dimension_P"]), ("n", c["dimension_n"])):
        for v in d["valores"]:
            for s in range(1, 11):
                o = gen_cal() if dim == "P" else generar_conjuntivo(5, 8, v, 1, familias=14, limpias_por_ranura=0,
                                                                   interacciones=10, ranuras=RANURAS)
                P = v if dim == "P" else d["P"]
                t0 = time.process_time()
                res = recocido_simulado(o, semilla_busqueda=s, max_propuestas=P,
                                        **{k: par[k] for k in ("tau0", "alfa")})
                cpu = time.process_time() - t0
                costo.append({"dimension": dim, "P": P, "n": o.n, "semilla": s, "Q": o.consultas,
                              "cota": o.n * min(1 + P, o.tamano_espacio()), "distintas": res.configuraciones_distintas,
                              "evaluaciones": o.evaluaciones, "cpu": cpu})
    return {"filas": filas, "tabla": tabla, "costo": costo}


def inicio_azar(o, s):
    import random

    rng = random.Random(f"inicio|{s}")
    return o.config([rng.choice(o.opciones[r]) for r in o.ranuras], temperatura=o.temperaturas[0])


def resumir_costo(costo):
    salida = {}
    for dim in ("P", "n"):
        xs = sorted({f[dim] for f in costo if f["dimension"] == dim})
        grupo = lambda x: [f for f in costo if f["dimension"] == dim and f[dim] == x]
        q = [statistics.fmean(f["Q"] for f in grupo(x)) for x in xs]
        cota = [grupo(x)[0]["cota"] for x in xs]
        cpu = [statistics.fmean(f["cpu"] for f in grupo(x)) for x in xs]
        ev = [statistics.fmean(f["evaluaciones"] for f in grupo(x)) for x in xs]
        a, b = ajustar_combinacion(cpu, [ev, q])
        salida[dim] = {"x": xs, "Q_medio": q, "Q_min": [min(f["Q"] for f in grupo(x)) for x in xs],
                       "Q_max": [max(f["Q"] for f in grupo(x)) for x in xs], "cota": cota,
                       "cociente_Q_cota": [qq / cc for qq, cc in zip(q, cota)],
                       "pendiente_loglog_Q": pendiente_loglog(xs, q), "pendiente_loglog_cota": pendiente_loglog(xs, cota),
                       "cpu_medio": cpu, "cpu_ajuste": {"a_por_evaluacion": a, "b_por_consulta": b},
                       "pendiente_loglog_cpu": pendiente_loglog(xs, cpu)}
    return salida


def resumir_peor_caso(filas):
    salida = {}
    for dim in ("k", "n", "T"):
        fs = [f for f in filas if f["dimension"] == dim]
        xs = [f[dim] for f in fs]
        cpu = [statistics.fmean(f["cpu"]) for f in fs]
        c = ajustar_constante(cpu, [f["Q_teorico"] for f in fs])
        salida[dim] = {"x": xs, "Q": [f["Q"] for f in fs], "Q_teorico": [f["Q_teorico"] for f in fs],
                       "K": [f["K"] for f in fs], "K_teorico": [f["K_teorico"] for f in fs],
                       "cpu_medio": cpu, "cpu_min": [min(f["cpu"]) for f in fs], "cpu_max": [max(f["cpu"]) for f in fs],
                       "cpu_constante_por_consulta": c, "pendiente_loglog_Q": pendiente_loglog(xs, [f["Q"] for f in fs]),
                       "pendiente_loglog_cpu": pendiente_loglog(xs, cpu) if min(xs) > 0 else None,
                       "Q_igual_a_teoria": all(f["Q"] == f["Q_teorico"] for f in fs),
                       "K_igual_a_teoria": all(f["K"] == f["K_teorico"] for f in fs)}
    return salida


def figuras(d):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    import sys
    sys.path.insert(0, str(rutas.RAIZ / "scripts"))
    from fase6_figuras import OBSERVADO, SUPERFICIE, TEORICO, TEXTO, TEXTO2, estilo, numero

    rutas_figs = []
    pc = d["temperatura"]["resumen_peor_caso"]
    etiquetas = {"k": "k (opciones por ranura), m = 5, |T| = 3, n = 20", "n": "n (instancias), k = 3, |T| = 3",
                 "T": "|T| (niveles de temperatura), k = 6, n = 20"}
    fig, ejes = plt.subplots(2, 3, figsize=(15, 8), facecolor=SUPERFICIE)
    for j, dim in enumerate(("k", "n", "T")):
        r = pc[dim]
        for i, (obs, teo, etiq) in enumerate(((r["Q"], r["Q_teorico"], "Q (consultas)"),
                                               (r["cpu_medio"], [r["cpu_constante_por_consulta"] * q for q in r["Q_teorico"]],
                                                "Tiempo de CPU (s)"))):
            ax = ejes[i][j]
            estilo(ax)
            ax.plot(r["x"], teo, "--", color=TEORICO, linewidth=2,
                    label="teoría n·|T|·k^m" + (" (sin escalar)" if i == 0 else " × constante ajustada"))
            if i == 0:
                ax.plot(r["x"], obs, "o", color=OBSERVADO, markersize=6, label="observado")
            else:
                ax.errorbar(r["x"], obs, yerr=[[o - mn for o, mn in zip(obs, r["cpu_min"])],
                                               [mx - o for o, mx in zip(obs, r["cpu_max"])]],
                            fmt="o", color=OBSERVADO, capsize=3, label="observado (media; mín–máx)")
            ax.set_xscale("log")
            ax.set_yscale("log")
            ax.set_xticks(r["x"])
            ax.set_xticklabels([numero(x) for x in r["x"]])
            ax.minorticks_off()
            ax.set_xlabel(etiquetas[dim], fontsize=9, color=TEXTO)
            ax.set_ylabel(etiq, fontsize=9, color=TEXTO)
            pend = r["pendiente_loglog_Q"] if i == 0 else r["pendiente_loglog_cpu"]
            ax.set_title(f"pendiente log-log observada: {pend:.2f}", fontsize=8, color=TEXTO2)
            ax.legend(fontsize=7, frameon=False)
    fig.suptitle("Backtracking con la temperatura como sexta ranura: peor caso construido", fontsize=11, color=TEXTO)
    fig.text(0.5, 0.005, "Tiempo de CPU con el oráculo sintético; no es tiempo de GPU.", ha="center", fontsize=8.5,
             color=TEXTO2)
    fig.tight_layout(rect=(0, 0.03, 1, 0.96))
    ruta = rutas.dir_figuras() / "fase7_backtracking_temperatura.png"
    fig.savefig(ruta, dpi=150, facecolor=SUPERFICIE)
    plt.close(fig)
    rutas_figs.append(ruta)

    rc = d["recocido"]["resumen_costo"]
    fig, ejes = plt.subplots(1, 2, figsize=(11, 4.2), facecolor=SUPERFICIE)
    for ax, dim, et in ((ejes[0], "P", "P (propuestas), n = 100"), (ejes[1], "n", "n (instancias), P = 100")):
        r = rc[dim]
        estilo(ax)
        ax.plot(r["x"], r["cota"], "--", color=TEORICO, linewidth=2, label="cota n·min(1 + P, |C|)")
        ax.errorbar(r["x"], r["Q_medio"], yerr=[[q - mn for q, mn in zip(r["Q_medio"], r["Q_min"])],
                                                [mx - q for q, mx in zip(r["Q_medio"], r["Q_max"])]],
                    fmt="o", color=OBSERVADO, capsize=3, label="observado (media de 10; mín–máx)")
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xticks(r["x"])
        ax.set_xticklabels([numero(x) for x in r["x"]])
        ax.minorticks_off()
        ax.set_xlabel(et, fontsize=9, color=TEXTO)
        ax.set_ylabel("Q (consultas nuevas)", fontsize=9, color=TEXTO)
        ax.set_title(f"pendiente log-log: obs. {r['pendiente_loglog_Q']:.2f} · cota {r['pendiente_loglog_cota']:.2f}",
                     fontsize=8, color=TEXTO2)
        ax.legend(fontsize=7, frameon=False)
    fig.suptitle("Recocido simulado: consultas frente a su cota", fontsize=11, color=TEXTO)
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    ruta = rutas.dir_figuras() / "fase7_recocido_costo.png"
    fig.savefig(ruta, dpi=150, facecolor=SUPERFICIE)
    plt.close(fig)
    rutas_figs.append(ruta)

    tabla = d["recocido"]["tabla"]
    variantes = list(dict.fromkeys(f["variante"] for f in tabla))
    metodos = list(dict.fromkeys(f["metodo"] for f in tabla))
    colores = ["#2a78d6", "#eb6834", "#1f9e74", "#8a5cc4", "#c9a227"]
    fig, ejes = plt.subplots(1, len(variantes), figsize=(4.2 * len(variantes), 4), facecolor=SUPERFICIE, sharey=True)
    for ax, v in zip(ejes, variantes):
        estilo(ax)
        for color, m, linea, marca in zip(colores, metodos, ["-", "--", "-", "-", "-"], ["o", "s", "^", "D", "v"]):
            fs = sorted((f for f in tabla if f["variante"] == v and f["metodo"] == m), key=lambda f: f["B"])
            ax.plot([f["B"] for f in fs], [100 * f["regret_medio"] for f in fs], linestyle=linea, marker=marca,
                    color=color, label=m, markersize=5 if m == "algoritmo3" else 4,
                    linewidth=2.6 if m == "algoritmo3" else 1.4, zorder=1 if m == "algoritmo3" else 2)
        ax.set_xscale("log")
        ax.set_xticks([2000, 5000, 10000])
        ax.set_xticklabels(["2.000", "5.000", "10.000"])
        ax.minorticks_off()
        ax.set_title(ROTULOS.get(v, v), fontsize=9, color=TEXTO)
        ax.set_xlabel("B (consultas)", fontsize=9, color=TEXTO)
    ejes[0].set_ylabel("regret medio (puntos)", fontsize=9, color=TEXTO)
    ejes[-1].legend(fontsize=7, frameon=False)
    fig.suptitle("Recocido simulado frente al Algoritmo 3 con el mismo presupuesto (sintético)", fontsize=11,
                 color=TEXTO)
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    ruta = rutas.dir_figuras() / "fase7_recocido_calidad.png"
    fig.savefig(ruta, dpi=150, facecolor=SUPERFICIE)
    plt.close(fig)
    rutas_figs.append(ruta)
    return rutas_figs


def tabla_md(d):
    lineas = ["## Recocido simulado frente al Algoritmo 3 (sintético)", "",
              "| Variante | B | Método | Corridas | Consultas medias | Regret medio | Prob. de elegir una óptima |",
              "|---|---|---|---|---|---|---|"]
    for f in d["recocido"]["tabla"]:
        lineas.append(f"| {f['variante']} | {f['B']} | {f['metodo']} | {f['corridas']} | {f['consultas_medias']:.0f} | "
                      f"{100 * f['regret_medio']:.2f} | {f['prob_elegir_mejor']:.0%} |")
    lineas += ["", "## Backtracking con temperatura, caso típico", "",
               "| |T| | Semillas | Óptimo correcto | Fracción media de hojas | Fracción media de consultas |",
               "|---|---|---|---|---|"]
    for Tn in sorted({f["T"] for f in d["temperatura"]["tipico"]}):
        fs = [f for f in d["temperatura"]["tipico"] if f["T"] == Tn]
        lineas.append(f"| {Tn} | {len(fs)} | {sum(abs(f['optimo_backtracking'] - f['optimo_fuerza_bruta']) < 1e-12 for f in fs)}"
                      f"/{len(fs)} | {statistics.fmean(f['hojas'] / f['hojas_peor_caso'] for f in fs):.3f} | "
                      f"{statistics.fmean(f['Q'] / f['Q_peor_caso'] for f in fs):.3f} |")
    return "\n".join(lineas) + "\n"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", action="store_true")
    ap.add_argument("--correr", action="store_true")
    ap.add_argument("--figuras", action="store_true")
    args = ap.parse_args()
    if args.plan:
        print("plan escrito en", escribir_plan(NOMBRE_PLAN, PLAN))
    if args.correr:
        plan, traza = exigir_plan_en_git(NOMBRE_PLAN)
        t0 = time.time()
        temp = experimento_temperatura(plan)
        temp["resumen_peor_caso"] = resumir_peor_caso(temp["peor_caso"])
        rec = experimento_recocido(plan)
        rec["resumen_costo"] = resumir_costo(rec["costo"])
        datos = {**traza, "temperatura": temp, "recocido": rec, "segundos_totales": time.time() - t0}
        guardar_resultado("fase7_variantes_sinteticas", descripcion=PLAN["descripcion"], parametros=plan,
                          semilla="ver el plan", datos=datos)
        (rutas.dir_resultados() / "fase7_variantes_sinteticas.md").write_text(tabla_md(datos), encoding="utf-8")
        print(tabla_md(datos))
    if args.figuras:
        for r in figuras(cargar_resultado("fase7_variantes_sinteticas")["datos"]):
            print("→", r)
