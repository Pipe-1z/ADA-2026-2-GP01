"""Tabla del costo fijo por evaluación (informe final, §6.4). Sin GPU: solo lee resultados/.

Pregunta: ¿cuánto cuesta en tiempo de GPU una estrategia que hace muchas evaluaciones pequeñas
(Successive Halving con n₀ pequeño) frente a lo que dice su número de consultas?

- A. Lo medido en la T4 (resultados/fase7_tiempo.json): segundos por evaluación y por consulta para
  n = 10, 25, 50 y 100, sin modelo de por medio.
- B. El ajuste T(n) = a + b·n del mismo archivo: segundos por consulta a/n + b. Para n por debajo del
  menor n medido es una extrapolación y se marca.
- C. Successive Halving sobre el vecindario doble del plan de la Fase 7 (490 configuraciones, n = 100),
  con reutilización (cada evaluación genera solo sus instancias nuevas). Consultas Q y evaluaciones E
  salen del calendario de rondas (``rondas_sh``); el tiempo predicho es a·E + b·Q. Supuesto: una
  evaluación cuesta a + b·(consultas nuevas que genera) y una evaluación sin consultas nuevas no cuesta.
- D. Sesiones reales de la bitácora (resultados/fase7_sesiones.json, numeración de
  resultados/fase7_sesiones_transcritas.json): consultas nuevas y duración entre el inicio y el último
  avance registrado. Incluyen la carga del modelo y del caché, así que son un contraste, no una medición limpia.

Uso: python scripts/fase8_costo_fijo.py   →  resultados/fase8_costo_fijo.json y .md
"""

import datetime as dt

from oraculo_ada import rutas
from oraculo_ada.algoritmos.successive_halving import costo_sh, rondas_sh
from oraculo_ada.registro import cargar_resultado, guardar_resultado

VECINOS = 490            # C(5,2) · 7 · 7, el vecindario doble de la Fase 7
N = 100
N0_MODELO = [1, 2, 4, 5, 10, 25, 50, 100]
N0_SH = [1, 2, 4, 8, 16, 32]
N0_DEL_PLAN = 2          # resultados/fase7_plan.json, estrategia (c)


def calendario_sh(num, n0, n):
    """Evaluaciones que generan consultas (E) y consultas nuevas (Q), con reutilización y completando al ganador."""
    rondas = rondas_sh(num, n0, n)
    E = Q = 0
    previo = 0
    for s, nr in rondas:
        if nr > previo:
            E += s
            Q += s * (nr - previo)
        previo = nr
    if previo < n:
        E += 1
        Q += n - previo
    c = costo_sh(num, n0, n)
    assert Q == c["con_reutilizar"] + c["completar_ganador"]
    return {"rondas": len(rondas), "evaluaciones": E, "consultas": Q, "por_ronda": rondas}


def calcular():
    t = cargar_resultado("fase7_tiempo")["datos"]
    a, b = t["ajuste_a_mas_b_n"]["a"], t["ajuste_a_mas_b_n"]["b"]
    n_min = min(t["n"])
    spc_100_medido = t["segundos_medios"][t["n"].index(N)] / N

    medido = [{"n": n, "segundos_por_evaluacion": s, "segundos_por_consulta": s / n,
               "cociente_frente_a_n100": (s / n) / spc_100_medido}
              for n, s in zip(t["n"], t["segundos_medios"])]

    spc_100_modelo = a / N + b
    modelo = [{"n0": n0, "segundos_por_evaluacion": a + b * n0, "segundos_por_consulta": a / n0 + b,
               "cociente_frente_a_n100": (a / n0 + b) / spc_100_modelo, "extrapolacion": n0 < n_min}
              for n0 in N0_MODELO]

    completo_Q, completo_T = VECINOS * N, VECINOS * (a + b * N)
    sh = []
    for n0 in N0_SH:
        c = calendario_sh(VECINOS, n0, N)
        T = a * c["evaluaciones"] + b * c["consultas"]
        sh.append({"n0": n0, "rondas": c["rondas"], "evaluaciones": c["evaluaciones"], "consultas": c["consultas"],
                   "segundos_predichos": T, "segundos_por_consulta": T / c["consultas"],
                   "fraccion_consultas_frente_a_completo": c["consultas"] / completo_Q,
                   "fraccion_tiempo_frente_a_completo": T / completo_T,
                   "fraccion_del_tiempo_en_costo_fijo": a * c["evaluaciones"] / T,
                   "primera_ronda_extrapolada": n0 < n_min, "del_plan": n0 == N0_DEL_PLAN})

    bitacora = cargar_resultado("fase7_sesiones")
    numeracion = cargar_resultado("fase7_sesiones_transcritas")["datos"]["numeracion"]["sesiones_con_bitacora"]
    numero = {x["libro_al_empezar"]: x["sesion"] for x in numeracion}
    sesiones = []
    for x in bitacora:
        ini = dt.datetime.fromisoformat(x["inicio"])
        fin = dt.datetime.fromisoformat(x["ultimo_avance"])
        seg = (fin - ini).total_seconds()
        fila = {"sesion": numero[x["libro_al_empezar"]], "paso": x["paso"], "consultas_nuevas": x["consultas_nuevas"],
                "segundos": seg, "segundos_por_consulta": seg / x["consultas_nuevas"]}
        if x["paso"] == "subespacio":
            # 32 configuraciones evaluadas sobre las 100 instancias, todas nuevas: 32 evaluaciones completas.
            evaluaciones = x["consultas_nuevas"] // N
            fila["segundos_predichos"] = evaluaciones * (a + b * N)
            fila["cociente_observado_predicho"] = seg / fila["segundos_predichos"]
        sesiones.append(fila)
    sesiones.sort(key=lambda f: f["sesion"])
    estrategia = cargar_resultado("fase7_estrategia")["datos"]

    return {"a": a, "b": b, "n_medidos": t["n"], "segundos_por_consulta_n100_medido": spc_100_medido,
            "segundos_por_consulta_n100_modelo": spc_100_modelo, "medido": medido, "modelo": modelo,
            "successive_halving": {"vecinos": VECINOS, "n": N, "consultas_completo": completo_Q,
                                   "segundos_completo": completo_T, "filas": sh},
            "sesiones": sesiones,
            "sesion_6_segundos_medidos_en_codigo": estrategia["segundos_sesion"],
            "sesion_6_consultas_nuevas": estrategia["consultas_nuevas_sesion"]}


def f(x, d=2):
    return f"{x:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def tabla_md(d):
    L = ["# Costo fijo por evaluación (generado por `scripts/fase8_costo_fijo.py`; no editar a mano)", "",
         f"Ajuste de `fase7_tiempo.json`: T(n) = a + b·n con a = {f(d['a'])} s y b = {f(d['b'], 3)} s.", "",
         "## A. Medido en la T4 (sin modelo)", "",
         "| n | s por evaluación | s por consulta | frente a n = 100 |", "|---|---|---|---|"]
    L += [f"| {r['n']} | {f(r['segundos_por_evaluacion'], 1)} | {f(r['segundos_por_consulta'])} | "
          f"{f(r['cociente_frente_a_n100'])}× |" for r in d["medido"]]
    L += ["", "## B. Modelo a/n₀ + b (* = extrapolación: n₀ menor que el menor n medido)", "",
          "| n₀ | s por evaluación | s por consulta | frente a n = 100 |", "|---|---|---|---|"]
    L += [f"| {r['n0']}{'*' if r['extrapolacion'] else ''} | {f(r['segundos_por_evaluacion'], 1)} | "
          f"{f(r['segundos_por_consulta'])} | {f(r['cociente_frente_a_n100'], 1)}× |" for r in d["modelo"]]
    s = d["successive_halving"]
    L += ["", f"## C. Successive Halving sobre {s['vecinos']} configuraciones, n = {s['n']}, con reutilización", "",
          f"Referencia: evaluar las {s['vecinos']} completas = {f(s['consultas_completo'], 0)} consultas y "
          f"{f(s['segundos_completo'] / 3600, 1)} h.", "",
          "| n₀ | rondas | evaluaciones E | consultas Q | horas predichas | s por consulta | Q / completo | "
          "tiempo / completo | tiempo en costo fijo |", "|---|---|---|---|---|---|---|---|---|"]
    L += [f"| {r['n0']}{'*' if r['primera_ronda_extrapolada'] else ''}{' (plan)' if r['del_plan'] else ''} | "
          f"{r['rondas']} | {r['evaluaciones']} | {f(r['consultas'], 0)} | {f(r['segundos_predichos'] / 3600, 1)} | "
          f"{f(r['segundos_por_consulta'])} | {f(100 * r['fraccion_consultas_frente_a_completo'], 1)} % | "
          f"{f(100 * r['fraccion_tiempo_frente_a_completo'], 1)} % | "
          f"{f(100 * r['fraccion_del_tiempo_en_costo_fijo'], 0)} % |" for r in s["filas"]]
    L += ["", "## D. Sesiones reales (bitácora; incluyen carga del modelo y del caché)", "",
          "| sesión | paso | consultas nuevas | horas | s por consulta | predicho (solo subespacio) |",
          "|---|---|---|---|---|---|"]
    for r in d["sesiones"]:
        pred = (f"{f(r['segundos_predichos'] / 3600, 2)} h (observado/predicho {f(r['cociente_observado_predicho'])})"
                if "segundos_predichos" in r else "—")
        L.append(f"| {r['sesion']} | {r['paso']} | {f(r['consultas_nuevas'], 0)} | {f(r['segundos'] / 3600, 2)} | "
                 f"{f(r['segundos_por_consulta'])} | {pred} |")
    L += ["", f"Sesión 6, medido por el código (`fase7_estrategia.json`): {f(d['sesion_6_segundos_medidos_en_codigo'], 0)} s "
              f"para {f(d['sesion_6_consultas_nuevas'], 0)} consultas nuevas.", ""]
    return "\n".join(L)


def main():
    datos = calcular()
    guardar_resultado("fase8_costo_fijo", descripcion="Informe §6.4: costo fijo por evaluación y su efecto en "
                      "Successive Halving con n0 pequeño, desde fase7_tiempo.json y la bitácora de sesiones",
                      parametros={"vecinos": VECINOS, "n": N, "n0_modelo": N0_MODELO, "n0_sh": N0_SH,
                                  "n0_del_plan": N0_DEL_PLAN,
                                  "supuesto": "una evaluación cuesta a + b·(consultas nuevas); sin nuevas no cuesta"},
                      semilla=None, datos=datos)
    md = tabla_md(datos)
    (rutas.RAIZ / "resultados" / "fase8_costo_fijo.md").write_text(md, encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
