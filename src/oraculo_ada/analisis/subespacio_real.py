"""Análisis del subespacio real de la Fase 7 (d) a partir de resultados/fase7_subespacio.json.

No usa el oráculo: solo las 32 precisiones ya guardadas. Escribe
resultados/fase7_subespacio_analisis.json y la tabla resultados/fase7_subespacio_analisis.md.

Uso: python -m oraculo_ada.analisis.subespacio_real
"""

import itertools
import statistics

from .. import rutas
from ..registro import cargar_resultado, guardar_resultado

MAX_PASADAS = 3


def vecinos(x):
    """Las m configuraciones a un cambio (cada ranura tiene 2 opciones, codificadas 0 y 1)."""
    for i in range(len(x)):
        yield i, x[:i] + (1 - x[i],) + x[i + 1:]


def optimos_locales(acc):
    """(estrictos o con empate) x tal que ningún vecino a un cambio tiene mayor precisión."""
    return [x for x in acc if all(acc[y] <= acc[x] for _, y in vecinos(x))]


def coordenadas_sin_poda(acc, inicio, orden):
    """Algoritmo 3 sin poda: (final, número de configuraciones distintas evaluadas)."""
    x, vistas = inicio, {inicio}
    for _ in range(MAX_PASADAS):
        mejoro = False
        for i in orden:
            y = x[:i] + (1 - x[i],) + x[i + 1:]
            vistas.add(y)
            if acc[y] > acc[x]:
                x, mejoro = y, True
        if not mejoro:
            break
    return x, len(vistas)


def coordenadas_todas_las_podas(acc, inicio, orden):
    """Todas las corridas posibles del Algoritmo 3 con poda permanente.

    La poda depende de las trazas, que no están en la tabla de precisiones. Se enumeran todas las
    decisiones posibles: una opción solo puede podarse cuando al probarla no mejora. Devuelve un
    conjunto de (final, configuraciones distintas, podas (ranura, opción), convergió).
    """
    salidas = set()

    def seguir(pasada, pos, x, mejoro, podadas, vistas):
        if pos == len(orden):
            if not mejoro:
                salidas.add((x, len(vistas), podadas, True))
            elif pasada == MAX_PASADAS:
                salidas.add((x, len(vistas), podadas, False))
            else:
                seguir(pasada + 1, 0, x, False, podadas, vistas)
            return
        i = orden[pos]
        if (i, 1 - x[i]) in podadas:
            seguir(pasada, pos + 1, x, mejoro, podadas, vistas)
            return
        y = x[:i] + (1 - x[i],) + x[i + 1:]
        if acc[y] > acc[x]:
            seguir(pasada, pos + 1, y, True, podadas, vistas | {y})
        else:
            seguir(pasada, pos + 1, x, mejoro, podadas, vistas | {y})
            seguir(pasada, pos + 1, x, mejoro, podadas | {(i, 1 - x[i])}, vistas | {y})

    seguir(1, 0, inicio, False, frozenset(), frozenset({inicio}))
    return salidas


def efectos(acc, m):
    """Efecto principal de cada ranura y diferencia de efectos de cada par (en puntos).

    Principal(p): media de Acc con la opción 1 menos media con la opción 0.
    Interacción(p, q): (efecto de p cuando q = 1) − (efecto de p cuando q = 0).
    """
    media = lambda f: statistics.fmean(v for x, v in acc.items() if f(x))
    principal = {p: 100 * (media(lambda x: x[p] == 1) - media(lambda x: x[p] == 0)) for p in range(m)}
    inter = {}
    for p, q in itertools.combinations(range(m), 2):
        ef = [media(lambda x: x[p] == 1 and x[q] == b) - media(lambda x: x[p] == 0 and x[q] == b) for b in (0, 1)]
        ef_q = [media(lambda x: x[q] == 1 and x[p] == b) - media(lambda x: x[q] == 0 and x[p] == b) for b in (0, 1)]
        inter[p, q] = {"interaccion": 100 * (ef[1] - ef[0]), "efecto_p_segun_q": [100 * e for e in ef],
                       "efecto_q_segun_p": [100 * e for e in ef_q]}
    return principal, inter


def cambios_de_signo(acc, m):
    """Para cada par {p, q}: contextos (valores de las otras ranuras) donde mejorar o no p depende de q."""
    r = {}
    for p, q in itertools.permutations(range(m), 2):
        n = 0
        for x in acc:
            if x[p] or x[q]:
                continue
            y = lambda a, b: tuple(a if i == p else b if i == q else v for i, v in enumerate(x))
            d0, d1 = acc[y(1, 0)] - acc[y(0, 0)], acc[y(1, 1)] - acc[y(0, 1)]
            n += d0 * d1 < 0
        r[p, q] = n
    return r


def analizar():
    d = cargar_resultado("fase7_subespacio")["datos"]
    ranuras, opciones = list(d["opciones"]), d["opciones"]
    m = len(ranuras)
    acc = {}
    for clave, v in d["precision_por_configuracion"].items():
        idx = [int(i) for i in clave.split(",")[:m]]
        acc[tuple(opciones[r].index(i) for r, i in zip(ranuras, idx))] = v
    real = lambda x: {r: opciones[r][b] for r, b in zip(ranuras, x)}
    mejor = max(acc.values())
    inicio = (0,) * m

    coord = d["comparacion"]["coordenadas"]
    final = tuple(opciones[r].index(coord["config"][r]) for r in ranuras)
    evaluadas = coord["consultas_si_fuera_nuevo"] // 100
    locales = optimos_locales(acc)

    # Escenarios de poda compatibles con lo observado (todas las ordenaciones de ranuras).
    compatibles = []
    for orden in itertools.permutations(range(m)):
        for fin, k, podas, conv in coordenadas_todas_las_podas(acc, inicio, orden):
            if fin == final and k == evaluadas:
                compatibles.append((orden, podas, conv))
    mejores_vecinos = [(i, y) for i, y in vecinos(final) if acc[y] > acc[final]]
    poda_obligada = {f"{ranuras[i]} = {opciones[ranuras[i]][y[i]]}": all((i, y[i]) in podas for _, podas, _ in compatibles)
                     for i, y in mejores_vecinos}

    # Algoritmo 3 sin poda, desde todos los inicios y en todos los órdenes.
    corridas = [coordenadas_sin_poda(acc, x, o) for x in acc for o in itertools.permutations(range(m))]
    desde_inicio = [coordenadas_sin_poda(acc, inicio, o) for o in itertools.permutations(range(m))]

    principal, inter = efectos(acc, m)
    signo = cambios_de_signo(acc, m)
    n_contextos = 2 ** (m - 2)
    azar = {}
    for k in (1, evaluadas, 16):                       # k configuraciones al azar sin repetir (control, exacto)
        orden = sorted(acc.values())
        from math import comb
        esperado = sum(v * (comb(i + 1, k) - comb(i, k)) for i, v in enumerate(orden)) / comb(32, k)
        n_opt = sum(abs(v - mejor) < 1e-12 for v in orden)
        azar[k] = {"consultas": 100 * k, "precision_esperada": esperado, "regret_esperado": mejor - esperado,
                   "prob_elegir_mejor": 1 - comb(32 - n_opt, k) / comb(32, k)}

    datos = {
        "optimo": mejor, "optimas": [real(x) for x, v in acc.items() if v == mejor],
        "precision_media": statistics.fmean(acc.values()),
        "optimos_locales": [{"config": real(x), "precision": acc[x]} for x in locales],
        "algoritmo3": {
            "inicio": real(inicio), "precision_inicio": acc[inicio], "final": real(final),
            "precision_final": acc[final], "configuraciones_evaluadas": evaluadas, "de": len(acc),
            "consultas": evaluadas * 100, "consultas_fuerza_bruta": len(acc) * 100,
            "final_es_optimo_local": final in locales,
            "vecinos_del_final": [{"ranura": ranuras[i], "a": opciones[ranuras[i]][y[i]], "precision": acc[y]}
                                  for i, y in vecinos(final)],
            "vecinos_mejores_no_tomados": list(poda_obligada),
            "escenarios_de_poda_compatibles": len(compatibles),
            "convergio_en_todos_los_escenarios": all(c for *_, c in compatibles),
            "esa_opcion_fue_podada_en_todos_los_escenarios": poda_obligada,
        },
        "algoritmo3_sin_poda": {
            "desde_el_mismo_inicio": {"ordenes": len(desde_inicio),
                                      "fraccion_llega_al_optimo": sum(acc[f] == mejor for f, _ in desde_inicio) / len(desde_inicio),
                                      "precision_media": statistics.fmean(acc[f] for f, _ in desde_inicio),
                                      "evaluadas_media": statistics.fmean(k for _, k in desde_inicio)},
            "todos_los_inicios_y_ordenes": {"corridas": len(corridas),
                                            "fraccion_llega_al_optimo": sum(acc[f] == mejor for f, _ in corridas) / len(corridas),
                                            "precision_media": statistics.fmean(acc[f] for f, _ in corridas),
                                            "evaluadas_media": statistics.fmean(k for _, k in corridas)},
        },
        "efecto_principal_puntos": {f"{ranuras[p]} {opciones[ranuras[p]][0]}→{opciones[ranuras[p]][1]}": e
                                    for p, e in principal.items()},
        "interacciones_puntos": {f"{ranuras[p]}×{ranuras[q]}": {
            **v, "contextos_con_cambio_de_signo": {f"{ranuras[p]} según {ranuras[q]}": signo[p, q],
                                                    f"{ranuras[q]} según {ranuras[p]}": signo[q, p]},
            "contextos": n_contextos} for (p, q), v in sorted(inter.items(), key=lambda t: -abs(t[1]["interaccion"]))},
        "muestreo_al_azar_sin_reposicion": azar,
        "heuristicas": d["comparacion"],
    }
    guardar_resultado("fase7_subespacio_analisis", descripcion="Análisis del subespacio real (Fase 7 d), sin consultas",
                      parametros={"fuente": "resultados/fase7_subespacio.json"}, semilla=None, datos=datos)
    lineas = ["| Método | Consultas | Precisión esperada | Regret medio | Prob. de elegir una óptima |", "|---|---|---|---|---|"]
    fila = lambda n, c, r, p: lineas.append(f"| {n} | {c} | {mejor - r:.2%} | {r:.2%} | {p:.0%} |")
    fila("Fuerza bruta", len(acc) * 100, 0, 1)
    fila("Algoritmo 3 (una corrida)", evaluadas * 100, coord["regret"], float(coord["regret"] < 1e-12))
    for k, v in azar.items():
        fila(f"Azar, {k} configuraciones completas", 100 * k, v["regret_esperado"], v["prob_elegir_mejor"])
    for nombre, v in d["comparacion"].items():
        if nombre != "coordenadas":
            fila(nombre, v.get("consultas", v.get("presupuesto")), v["regret_medio"], v["prob_elegir_mejor"])
    (rutas.dir_resultados() / "fase7_subespacio_analisis.md").write_text("\n".join(lineas) + "\n", encoding="utf-8")
    return datos


if __name__ == "__main__":
    import json

    print(json.dumps({k: v for k, v in analizar().items() if k != "heuristicas"}, indent=1, ensure_ascii=False))
