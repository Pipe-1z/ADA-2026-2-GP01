"""Valores del informe final: cada número que aparece en el texto sale de aquí (CLAUDE.md, regla 4).

Cada clave se calcula desde un archivo de ``resultados/`` (o, para los parámetros de análisis como δ,
se declara aquí con su justificación). ``armar.py`` reemplaza ``{{clave}}`` en las plantillas de
``docs/informe_final/capitulos/`` por el texto de esta tabla y falla si una clave no existe.

Formato: coma decimal y punto de miles, como la primera entrega (APA 7 en español).
"""

import math
import re

from oraculo_ada.experimentos.casos import ESTRATEGIAS_FASE5
from oraculo_ada.algoritmos.successive_halving import costo_sh
from oraculo_ada.registro import cargar_resultado

# Parámetros de análisis (no son resultados): nivel de confianza de las cotas de Hoeffding.
DELTA = 0.05
# Margen de entrega decidido el 22-nov-2026 antes de ver resultados (CLAUDE.md, regla 16); se comprueba
# contra el texto de la regla guardada en resultados/fase7_entrega.json.
MARGEN_ENTREGA = 0.03
# Comunicaciones personales del monitor (APA 7: solo en el texto, sin entrada en las referencias). Nombre y fecha
# (mes, sin día) confirmados por el autor el 3-dic-2026.
MONITOR_NOMBRE_APA = "J. Manoel"      # confirmado por el autor el 3-dic-2026
MONITOR_FECHA_TECHO = "noviembre de 2026"       # sin día: el autor no tiene la fecha exacta
MONITOR_FECHA_VARIANTES = "noviembre de 2026"


def cita_monitor(fecha):
    return f"({MONITOR_NOMBRE_APA}, comunicación personal, {fecha})"


def num(x, decimales=0):
    texto = f"{x:,.{decimales}f}"
    return texto.replace(",", "X").replace(".", ",").replace("X", ".")


def pct(x, decimales=0):
    return f"{num(100 * x, decimales)} %"


def sig(x, cifras=2):
    """Número con ``cifras`` cifras significativas (0,000079; 0,017; 0,14), para que texto y tablas coincidan."""
    if x == 0:
        return "0"
    return num(x, max(0, cifras - 1 - math.floor(math.log10(abs(x)))))


def pct_sig(x, decimales=2):
    """Porcentaje con ``decimales`` decimales; por debajo de 1 %, con dos cifras significativas (0,095 %)."""
    return pct(x, decimales) if abs(100 * x) >= 1 else f"{sig(100 * x)} %"


def eps_hoeffding(m, K, delta=DELTA):
    """ε tal que P(algún |Acc estimada − Acc| ≥ ε entre K configuraciones) ≤ δ con m instancias."""
    return math.sqrt(math.log(2 * K / delta) / (2 * m))


def m_hoeffding(eps, K, delta=DELTA):
    return math.ceil(math.log(2 * K / delta) / (2 * eps ** 2))


def valores():
    v = {}
    d = cargar_resultado("fase8_datos")["datos"]
    cat, bus, val, jun, des = d["catalogo"], d["busqueda"], d["validacion"], d["busqueda_y_validacion"], d["descartadas"]
    k_unicos = sorted(set(cat["k_p"]))
    assert len(k_unicos) == 1, "el texto supone el mismo k en todas las ranuras"
    v.update({
        "datos.m": num(cat["m"]), "datos.k": num(k_unicos[0]), "datos.k_relleno": num(k_unicos[0] - 2), "datos.suma_k": num(cat["suma_k_p"]),
        "datos.ranuras": ", ".join(f"`{r}`" for r in cat["ranuras"]),
        "datos.C": num(cat["espacio"]), "datos.log2C": num(cat["log2_espacio"]),
        "datos.num_temperaturas": num(cat["num_temperaturas"]),
        "datos.temperaturas": "{" + "; ".join(num(t, 1) for t in cat["temperaturas"]) + "}",
        "datos.C_temp": num(cat["espacio_con_temperatura"]),
        "datos.n_total": num(d["total"]), "datos.n_busqueda": num(bus["instancias"]),
        "datos.n_validacion": num(val["instancias"]), "datos.n_descartadas": num(des["instancias"]),
        "datos.restr_busqueda": num(bus["restricciones_promedio"], 2),
        "datos.restr_validacion": num(val["restricciones_promedio"], 2),
        "datos.restr_min": num(jun["restricciones_min"]), "datos.restr_max": num(jun["restricciones_max"]),
        "datos.tipos_busqueda": num(bus["tipos_de_restriccion"]), "datos.tipos_validacion": num(val["tipos_de_restriccion"]),
        "datos.tipos_juntas": num(jun["tipos_de_restriccion"]), "datos.familias": num(jun["familias"]),
        "datos.tipos_solo_validacion": ", ".join(f"`{t}`" for t in d["tipos_solo_en_validacion"]),
        "datos.exhaustiva_consultas": num(cat["espacio"] * bus["instancias"]),
        "datos.exhaustiva_temp_consultas": num(cat["espacio_con_temperatura"] * bus["instancias"]),
    })

    t = cargar_resultado("fase7_tiempo")["datos"]
    a, b = t["ajuste_a_mas_b_n"]["a"], t["ajuste_a_mas_b_n"]["b"]
    n = bus["instancias"]
    exhaustiva_s = cat["espacio"] * (a + b * n)
    v.update({"tiempo.a": num(a, 2), "tiempo.b": num(b, 2),
              "tiempo.spc_n100": num(t["segundos_por_consulta_n100"], 2),
              "tiempo.exhaustiva_dias": num(exhaustiva_s / 86400, 0)})

    e = cargar_resultado("fase7_entrega")
    assert "3 puntos" in e["parametros"]["regla"] and math.isclose(MARGEN_ENTREGA, 0.03)
    p = e["datos"]["precision_nueva"]
    m_val = val["instancias"]
    v.update({
        "hoeff.delta": num(DELTA, 2), "hoeff.confianza": pct(1 - DELTA),
        "hoeff.eps_1": num(eps_hoeffding(n, 1), 3), "hoeff.eps_1_pts": num(100 * eps_hoeffding(n, 1), 1),
        "hoeff.eps_val": num(eps_hoeffding(m_val, 1), 3), "hoeff.eps_val_pts": num(100 * eps_hoeffding(m_val, 1), 1),
        "hoeff.eps_C": num(eps_hoeffding(n, cat["espacio"]), 3),
        "hoeff.eps_C_pts": num(100 * eps_hoeffding(n, cat["espacio"]), 1),
        "hoeff.margen_pts": num(100 * MARGEN_ENTREGA), "hoeff.margen": num(MARGEN_ENTREGA, 2),
        "hoeff.m_margen": num(m_hoeffding(MARGEN_ENTREGA, 1)),
        "hoeff.p_entregada": pct(p), "hoeff.de_entregada": num(math.sqrt(p * (1 - p) / n), 3),
        "hoeff.de_entregada_pts": num(100 * math.sqrt(p * (1 - p) / n), 1),
    })
    v.update({"monitor.techo": cita_monitor(MONITOR_FECHA_TECHO),
              "monitor.variantes": cita_monitor(MONITOR_FECHA_VARIANTES)})
    v.update(valores_capitulo_4())
    v.update(valores_capitulo_5())
    v.update(valores_capitulo_6())
    v.update(valores_capitulo_7())
    v.update(valores_capitulos_8_a_10())
    v.update(valores_apendices())
    v.update(valores_manual())
    v.update(valores_g1())

    mc = cargar_resultado("fase8_mcnemar")["datos"]
    for parte in ("busqueda", "validacion"):
        d = mc[parte]
        v.update({f"mcnemar.{parte}.n": num(d["instancias"]),
                  f"mcnemar.{parte}.entregada": num(d["aciertos_entregada"]),
                  f"mcnemar.{parte}.anterior": num(d["aciertos_anterior"]),
                  f"mcnemar.{parte}.solo_entregada": num(d["solo_entregada"]),
                  f"mcnemar.{parte}.solo_anterior": num(d["solo_anterior"]),
                  f"mcnemar.{parte}.ambas": num(d["pasan_las_dos"]),
                  f"mcnemar.{parte}.ninguna": num(d["fallan_las_dos"]),
                  f"mcnemar.{parte}.p": num(d["p_mcnemar_exacta"], 3)})
    return v


# ---------------------------------------------------------------- capítulo 4

def _techo(archivo):
    return cargar_resultado(archivo)["datos"]["techo"]


# Las variantes calibradas se nombran por su techo, que se lee de su archivo de calibración.
ETIQUETA_C24 = f"Calibrado {_techo('calibracion_sintetico')} %"
ETIQUETA_C28 = f"Calibrado {_techo('calibracion_sintetico_28')} %"
FAMILIAS_PODA = [("peor_caso", "Peor caso construido"), ("calibrado_24", ETIQUETA_C24),
                 ("calibrado_28", ETIQUETA_C28), ("sin_limpias", "Conjuntivo, toda opción rompe alguna familia"),
                 ("disyuntivo", "Disyuntivo aleatorio")]
SAT_POR_VARIABLES = [10, 12, 14, 16]
RAZON_SAT = 4.26


def _fraccion(x):
    return f"{pct_sig(x['media'])} [{pct_sig(x['minimo'])}; {pct_sig(x['maximo'])}]"


def valores_capitulo_4():
    v = {}
    f3 = cargar_resultado("fase3_backtracking")["datos"]
    r = f3["resumen"]
    filas = []
    etiquetas = FAMILIAS_PODA + [(f"3sat_v{n}_r{RAZON_SAT}", f"3-SAT, v = {n}, razón {num(RAZON_SAT, 2)}")
                                 for n in SAT_POR_VARIABLES]
    for clave, etiqueta in etiquetas:
        i, c = r[clave]["indice"], r[clave]["cota"]
        filas.append(f"| {etiqueta} | {num(i['casos'])} | {num(i['hojas_peor_caso'])} | "
                     f"{_fraccion(i['fraccion_hojas'])} | {_fraccion(c['fraccion_hojas'])} |")
    v["tabla.poda"] = "\n".join(filas)
    v["fase3.corridas"] = num(f3["corridas"])
    v["fase3.casos"] = num(sum(x["indice"]["casos"] for x in r.values()))
    pc = r["peor_caso"]["indice"]
    v.update({"fase3.peor.nodos": num(pc["nodos_peor_caso"]), "fase3.peor.hojas": num(pc["hojas_peor_caso"]),
              "fase3.peor.consultas": num(pc["consultas_peor_caso"]),
              "fase3.peor.cotas": num(pc["nodos_peor_caso"] - pc["hojas_peor_caso"]),
              "fase3.peor.cpu": num(pc["segundos_cpu"]["media"], 1)})
    for clave in ("calibrado_24", "calibrado_28", "disyuntivo"):
        v[f"fase3.{clave}.hojas_indice"] = pct_sig(r[clave]["indice"]["fraccion_hojas"]["media"])  # como en la Tabla de poda
        v[f"fase3.{clave}.hojas_cota"] = pct_sig(r[clave]["cota"]["fraccion_hojas"]["media"])
        v[f"fase3.{clave}.optimo"] = pct(r[clave]["indice"]["optimo"]["media"], 0)
    sat = [r[f"3sat_v{n}_r{RAZON_SAT}"]["indice"]["fraccion_hojas"]["media"] for n in SAT_POR_VARIABLES]
    assert sat == sorted(sat, reverse=True), "el texto dice que la fracción baja al crecer v"
    v.update({"fase3.sat.v_min": num(SAT_POR_VARIABLES[0]), "fase3.sat.v_max": num(SAT_POR_VARIABLES[-1]),
              "fase3.sat.razon": num(RAZON_SAT, 2), "fase3.sat.frac_v_min": pct_sig(sat[0]),
              "fase3.sat.frac_v_max": pct_sig(sat[-1])})

    t = cargar_resultado("fase7_variantes_sinteticas")["datos"]["temperatura"]
    peor, tipico, res = t["peor_caso"], t["tipico"], t["resumen_peor_caso"]
    assert all(x["Q"] == x["Q_teorico"] and x["K"] == x["K_teorico"] for x in peor)
    assert all(x["optimo_backtracking"] == x["optimo_fuerza_bruta"] for x in tipico)
    v.update({"temp.peor.corridas": num(len(peor)), "temp.peor.pendiente_k": num(res["k"]["pendiente_loglog_Q"], 2),
              "temp.peor.k_min": num(min(res["k"]["x"])), "temp.peor.k_max": num(max(res["k"]["x"])),
              "temp.tipico.corridas": num(len(tipico)),
              "temp.tipico.semillas": num(len({x["semilla"] for x in tipico}))})
    filas = []
    for T in sorted({x["T"] for x in tipico}):
        xs = [x for x in tipico if x["T"] == T]
        fr = [x["hojas"] / x["hojas_peor_caso"] for x in xs]
        filas.append(f"| {T} | {num(xs[0]['hojas_peor_caso'])} | {num(len(xs))} | {pct(sum(fr) / len(fr), 1)} "
                     f"[{pct(min(fr), 1)}; {pct(max(fr), 1)}] | {num(len(xs))} de {num(len(xs))} |")
    v["tabla.temp_tipico"] = "\n".join(filas)
    return v


# ---------------------------------------------------------------- capítulo 5

VARIANTES = [("calibrado_24", ETIQUETA_C24), ("calibrado_28", ETIQUETA_C28), ("disyuntivo", "Disyuntivo"),
             ("sin_limpias", "Conjuntivo, toda opción rompe alguna familia")]
ETIQUETA_VARIANTE = dict(VARIANTES)
ESTRATEGIAS_2B = [("original", "Algoritmo 3 original"), ("sin_poda", "Sin poda"),
                  ("poda_por_pasada", "Poda que se olvida en cada pasada"), ("umbral_6", "Umbral de poda 6"),
                  ("poda_por_instancias", "Poda por instancias"), ("desempate_trazas", "Desempate por trazas"),
                  ("dos_ranuras", "Movimientos de dos ranuras (muestra)"), ("reinicios_5", "5 inicios"),
                  ("combinada", "Desempate por trazas y poda por instancias"),
                  ("combinada_reinicios_5", "Combinada con 5 inicios"),
                  ("combinada_dos_ranuras", "Combinada con dos ranuras")]
ESTRATEGIAS_4 = [("original", "Algoritmo 3 original"), ("dos_ranuras", "Movimientos de dos ranuras (muestra)"),
                 ("sh_512_n1", "SH sobre 512 al azar, n₀ = 1"), ("sh_4096_n1", "SH sobre 4.096 al azar, n₀ = 1"),
                 ("sh_4096_n4", "SH sobre 4.096 al azar, n₀ = 4"), ("sh_todo_n1", "SH sobre todo C, n₀ = 1"),
                 ("dos_ranuras_sh_n2", "Dos ranuras con filtro SH, n₀ = 2"),
                 ("dos_ranuras_sh_n8", "Dos ranuras con filtro SH, n₀ = 8")]
ESTRATEGIAS_5 = ESTRATEGIAS_FASE5[1:]          # sin el original (las mejoras se miden frente a él)
METODOS_RECOCIDO = [("algoritmo3", "Algoritmo 3"), ("reinicios", "Reinicios"), ("recocido", "Recocido"),
                    ("recocido_inicio_azar", "Recocido desde un inicio al azar")]
ESQUEMAS = [("uniforme", "Uniforme"), ("successive_halving", "SH"), ("ucb1", "UCB1")]


def _pts(x, decimales=1):
    return num(100 * x, decimales)


def valores_capitulo_5():
    v = {}
    # ---- 5.2 Successive Halving
    f = cargar_resultado("fase4_formula_sh")["datos"]
    assert not f["verificacion_formula"]["diferencias"] and not f["verificacion_codigo"]["diferencias"]
    v["sh.casos_formula"] = num(f["verificacion_formula"]["casos"])
    v["sh.casos_codigo"] = num(f["verificacion_codigo"]["casos"])
    cif = {(c["C"], c["n0"]): c for c in f["cifras"]}
    pr = cif[(32768, 1)]
    rho = sum(1 for x in pr["tope_100"]["n_r"] if x < 100)
    v.update({"sh.proy.rondas": num(pr["rondas"]), "sh.proy.rho": num(rho),
              "sh.proy.sin": num(pr["tope_100"]["sin_reutilizar"]), "sh.proy.con": num(pr["tope_100"]["con_reutilizar"]),
              "sh.proy.sin_tope": num(pr["sin_tope"]["sin_reutilizar"]),
              "sh.proy.parte1": num(2 ** pr["rondas"] * rho), "sh.proy.parte2": num(100 * (2 ** (pr["rondas"] - rho + 1) - 2)),
              "sh.proy.factor2": num(2 ** (pr["rondas"] - rho + 1) - 2),
              "sh.proy.con1": num(2 ** (pr["rondas"] - 1) * rho), "sh.proy.con2": num(100 * (2 ** (pr["rondas"] - rho) - 1))})
    assert 2 ** pr["rondas"] * rho + 100 * (2 ** (pr["rondas"] - rho + 1) - 2) == pr["tope_100"]["sin_reutilizar"]
    assert 2 ** (pr["rondas"] - 1) * rho + 100 * (2 ** (pr["rondas"] - rho) - 1) + 100 == pr["tope_100"]["con_reutilizar"]
    e = cif[(3840, 2)]
    v.update({"sh.e.C": num(3840), "sh.e.n0": num(2), "sh.e.formula": num(e["formula_enunciado"], 2),
              "sh.e.log2": num(e["log2_C"], 2), "sh.e.rondas": num(e["rondas"]),
              "sh.e.exacto": num(e["sin_tope"]["sin_reutilizar"]),
              "sh.e.t150_sin": num(e["tope_150"]["sin_reutilizar"]), "sh.e.t150_con": num(e["tope_150"]["con_reutilizar"]),
              "sh.e.t100_sin": num(e["tope_100"]["sin_reutilizar"]), "sh.e.t100_con": num(e["tope_100"]["con_reutilizar"]),
              "sh.e.ronda_tope": num(next(i for i, x in enumerate(e["sin_tope"]["n_r"]) if x > 150)),
              "sh.e.nr_tope": num(next(x for x in e["sin_tope"]["n_r"] if x > 150))})
    filas = []
    for c in f["cifras"]:
        filas.append(f"| {c['caso'].split(':')[0].capitalize()} | {num(c['C'])} | {num(c['n0'])} | {num(c['rondas'])} | "
                     f"{num(c['formula_enunciado'], 2)} | {num(c['sin_tope']['sin_reutilizar'])} | "
                     f"{num(c['tope_150']['sin_reutilizar'])} / {num(c['tope_150']['con_reutilizar'])} | "
                     f"{num(c['tope_100']['sin_reutilizar'])} / {num(c['tope_100']['con_reutilizar'])} | "
                     f"{num(costo_sh(c['C'], c['n0'], 100, 'piso')['sin_reutilizar'])} |")
    v["tabla.sh_cifras"] = "\n".join(filas)
    # Regla de sobrevivientes de la guía (piso): coincide con la del proyecto (techo) cuando |S| es potencia de 2
    for c in f["cifras"]:
        if c["C"] & (c["C"] - 1) == 0:
            assert costo_sh(c["C"], c["n0"], 100, "piso")["sin_reutilizar"] == c["tope_100"]["sin_reutilizar"]
    assert (costo_sh(98304, 1, 100, "piso")["sin_reutilizar"]
            == cargar_resultado("control_b")["datos"]["reglas"]["piso"]["consultas"])
    pb = cargar_resultado("fase4_probabilidad_sh")["datos"]["filas"]
    assert all(x["cota"] > 1 for x in pb), "el texto dice que la cota no informa en ningún caso"
    v["sh.prob.reps"] = num(pb[0]["repeticiones"])
    v["sh.tope_e"] = num(int(next(k for k in f["cifras"][0] if k.startswith("tope_") and k != "tope_100")[5:]))
    filas = []
    for x in pb:
        conj = "Muestra al azar" if x["conjunto"].startswith("muestra") else "Vecindario doble"
        filas.append(f"| {ETIQUETA_VARIANTE[x['caso']]} | {conj} | {num(x['candidatos'])} | {num(x['n0'])} | "
                     f"{pct(x['frecuencia_no_optimo'], 1)} (±{_pts(x['error_estandar'])}) | {_pts(x['perdida_media'], 2)} | "
                     f"{num(x['cota'], 2)} |")
    v["tabla.sh_prob"] = "\n".join(filas)
    vd = {x["caso"]: x for x in pb if x["conjunto"] == "vecindario_doble" and x["n0"] == 2}
    v["sh.prob.c24_vd_n2"] = pct(vd["calibrado_24"]["frecuencia_no_optimo"], 1)

    # ---- 5.3 coordenadas
    r = cargar_resultado("fase2_coordenadas_reproduccion")["datos"]
    o, a4 = r["veredictos_originales"], r["veredictos_a4cd966"]
    assert o["reproduce_exactamente"] and o["evaluaciones"] == o["evaluaciones_registro"]
    v.update({"coord.evaluaciones": num(o["evaluaciones"]), "coord.distintas": num(o["configuraciones_distintas"]),
              "coord.cobradas": num(o["consultas_cobradas"]), "coord.solicitadas": num(o["consultas_solicitadas"]),
              "coord.pasadas": num(o["pasadas"]), "coord.descartadas": num(o["opciones_descartadas"]),
              "coord.cota": num(o["cota_consultas"]), "coord.precision": pct(o["mejor_precision"]),
              "coord.config": "(" + ", ".join(str(o["mejor_config"][k]) for k in
                                               ("rol", "estrategia", "formato", "estilo", "cierre")) + ")",
              "coord.validacion": pct(o["validacion"]["precision"], 1),
              "coord.a4.paso": num(a4["primera_evaluacion_distinta"]["paso"]),
              "coord.a4.precision": pct(a4["escenarios_sin_gpu"]["mejor_precision_en_ese_momento"]),
              "coord.orden": ", ".join(f"`{x}`" for x in o["orden"])})
    rpar = cargar_resultado("fase2_coordenadas_reproduccion")["parametros"]
    cat = cargar_resultado("fase8_datos")["datos"]["catalogo"]
    I, m, k, T, n = rpar["max_pasadas"], cat["m"], cat["k_p"][0], cat["num_temperaturas"], rpar["instancias"]
    assert n * (1 + I * m * (k - 1) + T - 1) == o["cota_consultas"]
    v.update({"coord.I": num(I), "coord.umbral": num(rpar["umbral_traza"]),
              "coord.evals_cota": num(1 + I * m * (k - 1) + T - 1), "coord.evals_pasada": num(m * (k - 1)),
              "coord.evals_min": num(1 + m * (k - 1) + T - 1), "coord.cons_min": num(n * (1 + m * (k - 1) + T - 1))})

    # ---- 5.4 recocido
    rec = cargar_resultado("fase7_variantes_sinteticas")
    rp = rec["parametros"]["recocido"]["parametros"]
    v.update({"rec.tau0": num(rp["tau0"], 2), "rec.alfa": num(rp["alfa"], 2), "rec.P": num(rp["max_propuestas"])})
    tb = rec["datos"]["recocido"]["tabla"]
    Bs = sorted({x["B"] for x in tb})
    v["rec.B_max"] = num(Bs[-1])
    v["rec.Bs"] = ", ".join(num(b) for b in Bs)
    filas = []
    for var, et in VARIANTES:
        celdas = []
        for met, _ in METODOS_RECOCIDO:
            x = next(y for y in tb if y["variante"] == var and y["metodo"] == met and y["B"] == Bs[-1])
            celdas.append(f"{_pts(x['regret_medio'])} ({pct(x['prob_elegir_mejor'])})")
        filas.append(f"| {et} | " + " | ".join(celdas) + " |")
    v["tabla.recocido"] = "\n".join(filas)
    rc = rec["datos"]["recocido"]["resumen_costo"]
    v.update({"rec.costo.pend_P": num(rc["P"]["pendiente_loglog_Q"], 2), "rec.costo.pend_n": num(rc["n"]["pendiente_loglog_Q"], 2),
              "rec.costo.P_max": num(rc["P"]["x"][-1]), "rec.costo.coc_P_max": num(rc["P"]["cociente_Q_cota"][-1], 2),
              "rec.costo.P_min": num(rc["P"]["x"][0]), "rec.costo.coc_P_min": num(rc["P"]["cociente_Q_cota"][0], 2)})

    # ---- 5.5 y 5.6 reparto
    rr = cargar_resultado("fase5_reparto")
    res = rr["datos"]["resumen"]
    mults = sorted({int(b) for k in res for e in res[k].values() for b in e}, key=int)
    v["rep.mults"] = ", ".join(num(b) for b in mults)
    import re
    plan5 = cargar_resultado("fase5_plan")
    v["rep.reps"] = num(int(re.search(r"1 a (\d+)", plan5["reparto"]["repeticiones"]).group(1)))
    v["rep.casos"] = num(plan5["reparto"]["num_casos_por_variante"])
    for conj, clave in (("muestra_128", "muestra"), ("vecindario_doble", "vecindario")):
        filas = []
        for b in mults:
            celdas = []
            for esq, _ in ESQUEMAS:
                xs = [res[f"{var}|{conj}"][esq].get(str(b)) for var, _ in VARIANTES]
                if any(x is None for x in xs):
                    celdas.append("no factible")
                    continue
                pm = sum(x["prob_elegir_mejor"]["media"] for x in xs) / len(xs)
                rg = sum(x["regret_medio"]["media"] for x in xs) / len(xs)
                celdas.append(f"{pct(pm)} / {_pts(rg, 2)}")
            filas.append(f"| {num(b)} | " + " | ".join(celdas) + " |")
        v[f"tabla.reparto_{clave}"] = "\n".join(filas)
    # Comprobaciones de lo que el texto afirma sobre el reparto (Sección 5.5).
    for conj in ("muestra_128", "vecindario_doble"):
        for b in mults:
            media = {}
            for esq, _ in ESQUEMAS:
                xs = [res[f"{var}|{conj}"][esq].get(str(b)) for var, _ in VARIANTES]
                if all(x is not None for x in xs):
                    media[esq] = (sum(x["prob_elegir_mejor"]["media"] for x in xs) / len(xs),
                                  sum(x["regret_medio"]["media"] for x in xs) / len(xs))
            assert media["ucb1"][0] >= media["uniforme"][0] and media["ucb1"][1] <= media["uniforme"][1]
            if "successive_halving" in media:
                assert media["successive_halving"][0] > media["ucb1"][0]
                assert media["successive_halving"][1] < media["ucb1"][1]
    excepciones = []
    for var, et in VARIANTES:
        for conj, nombre in (("muestra_128", "la muestra al azar"), ("vecindario_doble", "el vecindario doble")):
            for b in mults:
                e = res[f"{var}|{conj}"]
                s, c, u = (e[x].get(str(b)) for x in ("successive_halving", "ucb1", "uniforme"))
                if s is not None:
                    assert s["prob_elegir_mejor"]["media"] > c["prob_elegir_mejor"]["media"] > -1
                    assert s["prob_elegir_mejor"]["media"] > u["prob_elegir_mejor"]["media"]
                    assert s["regret_medio"]["media"] < min(c["regret_medio"]["media"], u["regret_medio"]["media"])
                peor_p = c["prob_elegir_mejor"]["media"] < u["prob_elegir_mejor"]["media"]
                peor_r = c["regret_medio"]["media"] > u["regret_medio"]["media"]
                if peor_p or peor_r:
                    que = " y ".join(x for x, f in (("menor probabilidad de acierto", peor_p), ("mayor regret", peor_r)) if f)
                    excepciones.append(f"en el {et.lower()}, con {nombre} y b = {num(b)}, {que}"
                                       f" (acierto de {pct(c['prob_elegir_mejor']['media'], 1)} frente a {pct(u['prob_elegir_mejor']['media'], 1)}; regret de "
                                       f"{_pts(c['regret_medio']['media'], 2)} frente a {_pts(u['regret_medio']['media'], 2)} puntos)")
    v["rep.ucb1_excepciones"] = "; ".join(excepciones)
    v["rep.ucb1_num_excepciones"] = num(len(excepciones))
    v["rep.combinaciones"] = num(len(VARIANTES) * 2 * len(mults))
    # Recocido con el B mayor (Sección 5.4).
    def reg(var, met):
        return next(y for y in tb if y["variante"] == var and y["metodo"] == met and y["B"] == Bs[-1])["regret_medio"]
    for var in ("calibrado_24", "calibrado_28"):
        assert reg(var, "reinicios") == min(reg(var, m) for m, _ in METODOS_RECOCIDO)
    assert max(reg("sin_limpias", "recocido"), reg("sin_limpias", "recocido_inicio_azar")) < reg("sin_limpias", "reinicios")
    cat = cargar_resultado("fase8_datos")["datos"]["catalogo"]
    m, k = cat["m"], cat["k_p"][0]
    v.update({"vec.pares": num(m * (m - 1) // 2), "vec.k1": num(k - 1), "vec.tam": num(m * (m - 1) // 2 * (k - 1) ** 2)})
    for techo, archivo in ((24, "calibracion_sintetico"), (28, "calibracion_sintetico_28")):
        ob = cargar_resultado(archivo)["parametros"]["objetivos"]
        v.update({f"cal{techo}.opt": f"entre {pct(ob['precision_optima'][0])} y {pct(ob['precision_optima'][1])}"})
        v.update({"cal.ini": f"entre {pct(ob['precision_inicial'][0])} y {pct(ob['precision_inicial'][1])}",
                  "cal.coord": f"entre {pct(ob['coordenadas'][0])} y {pct(ob['coordenadas'][1])}",
                  "cal.azar": pct(ob["promedio_al_azar_menor_que"])})
    v.update({"var.c24": ETIQUETA_C24, "var.c28": ETIQUETA_C28,
              "var.c24_min": ETIQUETA_C24.lower(), "var.c28_min": ETIQUETA_C28.lower()})
    v.update(valores_estrategias())
    return v


def _celda_estrategia(x):
    return f"{pct(x['precision']['media'], 1)} ({pct(x['fraccion_optimo'])})"


def valores_estrategias():
    v = {}
    # Fase 2b
    d = cargar_resultado("fase2b_estrategias")["datos"]["resumen"]
    filas = []
    for clave, et in ESTRATEGIAS_2B:
        cons = sum(d[var][clave]["consultas_cobradas"]["media"] for var, _ in VARIANTES) / len(VARIANTES)
        filas.append(f"| {et} | " + " | ".join(_celda_estrategia(d[var][clave]) for var, _ in VARIANTES)
                     + f" | {num(cons)} |")
    v["tabla.estr_2b"] = "\n".join(filas)
    v["estr2b.casos"] = ", ".join(f"{num(d[var]['original']['precision']['n'])}" for var, _ in VARIANTES)
    peor = [d[var][c]["frente_a_original"]["empeora"] for var, _ in VARIANTES for c, _ in ESTRATEGIAS_2B]
    v["estr2b.empeora_max"] = num(max(peor))
    una_ranura = ("sin_poda", "poda_por_pasada", "umbral_6", "poda_por_instancias", "desempate_trazas", "combinada")
    for var in ("calibrado_24", "calibrado_28"):
        base = d[var]["original"]["precision"]["media"]
        assert all(d[var][c]["precision"]["media"] <= base + 1e-9 and d[var][c]["fraccion_optimo"] == 0 for c in una_ranura)
        assert all(d[var][c]["precision"]["media"] > base for c in ("dos_ranuras", "reinicios_5"))
    # Fase 4
    d4 = cargar_resultado("fase4_estrategias")["datos"]["resumen"]
    filas = []
    for clave, et in ESTRATEGIAS_4:
        cons = sum(d4[var][clave]["consultas_cobradas"]["media"] for var, _ in VARIANTES) / len(VARIANTES)
        filas.append(f"| {et} | " + " | ".join(_celda_estrategia(d4[var][clave]) for var, _ in VARIANTES)
                     + f" | {num(cons)} |")
    v["tabla.estr_4"] = "\n".join(filas)
    sh_todo = sum(d4[var]["sh_todo_n1"]["consultas_cobradas"]["media"] for var, _ in VARIANTES) / len(VARIANTES)
    f = cargar_resultado("fase4_formula_sh")["datos"]["cifras"]
    assert sh_todo == next(c for c in f if c["C"] == 32768 and c["n0"] == 1)["tope_100"]["con_reutilizar"]
    v["estr4.sh_todo"] = num(sh_todo)
    # Fase 5
    plan = cargar_resultado("fase5_plan")["estrategias"]
    e5 = cargar_resultado("fase5_estrategias")["datos"]["eleccion"]
    tb = e5["tabla"]
    filas = []
    for clave, et in ESTRATEGIAS_5:
        x = tb[clave]
        marca = " **(elegida)**" if clave == e5["elegida"] else ""
        filas.append(f"| {et}{marca} | " + " | ".join(_pts(x["mejora_por_variante"][var], 1) for var, _ in VARIANTES)
                     + f" | {_pts(x['promedio'], 2)} | {num(x['consultas_medias'])} | {'sí' if x['elegible'] else 'no'} |")
    v["tabla.estr_5"] = "\n".join(filas)
    v.update({"estr5.B": num(plan["presupuesto_de_eleccion"]),
              "estr5.Bs": ", ".join(num(b) for b in plan["presupuestos"]),
              "estr5.elegida": dict(ESTRATEGIAS_5)[e5["elegida"]],
              "estr5.inicios": num(plan["estrategias"]["reinicios"]["num_inicios"]),
              "estr5.ronda_filtro": num(e5["estimacion_fase7"]["detalle"]["consultas_exactas_por_ronda_de_filtro"]),
              "estr5.elegida_promedio": _pts(tb[e5["elegida"]]["promedio"], 2),
              "estr5.segunda": dict(ESTRATEGIAS_5)[e5["elegibles_en_orden"][1]],
              "estr5.segunda_promedio": _pts(tb[e5["elegibles_en_orden"][1]]["promedio"], 2)})
    return v


# ---------------------------------------------------------------- capítulo 6

ALG6 = {"fuerza_bruta": "Fuerza bruta", "backtracking_peor_caso": "Algoritmo 1, peor caso construido",
        "backtracking_3sat": "Algoritmo 1, 3-SAT aleatorio", "successive_halving": "Algoritmo 2, Successive Halving",
        "coordenadas": "Algoritmo 3, coordenadas", "uniforme": "Algoritmo 4, uniforme", "ucb1": "Algoritmo 4, UCB1"}
DIM6 = {"n": "n", "C": "|C|", "S": "|S|", "m": "m", "B": "B"}
MED6 = {"Q": "Q", "Q_sin": "Q sin reutilizar", "Q_con": "Q con reutilización", "K": "K", "CPU": "CPU (s)"}
TEO6 = {
    ("fuerza_bruta", "Q"): "|C|·n", ("fuerza_bruta", "CPU"): "a·|C| + b·|C|·n",
    ("backtracking_peor_caso", "Q"): "|C|·n", ("backtracking_peor_caso", "K"): "(|C| − 1)/(k − 1)",
    ("backtracking_peor_caso", "CPU"): "a·N + b·N·n, N = hojas + cotas",
    ("backtracking_3sat", "Q"): "peor caso |C|·n", ("backtracking_3sat", "K"): "peor caso (|C| − 1)/(k − 1)",
    ("backtracking_3sat", "CPU"): "peor caso, ∝ |C|·n",
    ("successive_halving", "Q_sin"): "exacta, Teorema 5.2", ("successive_halving", "Q_con"): "exacta, Proposición 5.4",
    ("successive_halving", "CPU"): "a·Σ|S_r| + b·Q_sin",
    ("coordenadas", "Q"): "c·n·[1 + I·m(k − 1)]", ("coordenadas", "CPU"): "a·E + b·Q",
    ("uniforme", "Q"): "|S|·n_u", ("uniforme", "CPU"): "a·|S| + b·|S|·n_u",
    ("ucb1", "Q"): "B", ("ucb1", "CPU"): "a + b·B (y b·B·|S| con |S| variable)",
}


def valores_capitulo_6():
    v = {}
    r = cargar_resultado("fase6_validacion")
    filas_json, par = r["datos"]["resumen"], r["parametros"]
    assert all(len(f["tamanos"]) >= 5 for f in filas_json), "el enunciado pide al menos 5 tamaños"
    filas, exactas = [], 0
    for f in filas_json:
        alg, dim, med = f["algoritmo"], f["dimension"], f["medida"]
        xs = f["eje_x"]
        dim_et = "n_u" if (alg == "uniforme" and dim == "m") else DIM6[dim]
        c = f["cocientes_frente_al_ajuste"]
        if f["curva_sin_ajuste"]:
            coc = "frente al peor caso: " + f"{sig(c['c1'])} a {sig(c['c2'])}"
        elif c["c1"] == c["c2"] == 1:
            coc = "1 (exacto)"
            exactas += 1
        else:
            coc = f"{num(c['c1'], 2)} a {num(c['c2'], 2)}"
        teo = TEO6[(alg, med)]
        celdas = [ALG6[alg], f"{dim_et}: {num(min(xs))} a {num(max(xs))} ({num(len(xs))})", MED6[med], teo,
                  num(f["pendiente_loglog_observada"], 2), num(f["pendiente_loglog_ajuste"], 2), coc]
        filas.append("| " + " | ".join(x.replace("|", r"\|") for x in celdas) + " |")
    v["tabla.fase6"] = "\n".join(filas)
    v.update({"f6.experimentos": num(len(par["experimentos"])), "f6.filas": num(len(filas_json)),
              "f6.exactas": num(exactas), "f6.corridas": num(r["datos"]["corridas"]),
              "f6.reps": num(len(par["repeticiones"])),
              "f6.tam_min": num(min(len(f["tamanos"]) for f in filas_json)),
              "f6.tam_max": num(max(len(f["tamanos"]) for f in filas_json))})
    v["f6.git"] = r["metadatos"]["git_hash"][:7]
    v["t4.git"] = cargar_resultado("fase7_tiempo")["metadatos"]["git_hash"][:7]
    sat = next(f for f in filas_json if f["algoritmo"] == "backtracking_3sat" and f["medida"] == "Q")
    v.update({"f6.sat.pend": num(sat["pendiente_loglog_observada"], 2), "f6.sat.pend_peor": num(sat["pendiente_loglog_ajuste"], 2),
              "f6.sat.v_min": num(min(sat["tamanos"])), "f6.sat.v_max": num(max(sat["tamanos"])),
              "f6.sat.c_max": sig(sat["cocientes_frente_al_ajuste"]["c2"]),
              "f6.sat.c_min": sig(sat["cocientes_frente_al_ajuste"]["c1"])})
    shn = next(f for f in filas_json if f["algoritmo"] == "successive_halving" and f["dimension"] == "n" and f["medida"] == "Q_sin")
    v["f6.sh_n.pend"] = num(shn["pendiente_loglog_observada"], 2)
    co = next(f for f in filas_json if f["algoritmo"] == "coordenadas" and f["dimension"] == "n" and f["medida"] == "Q")
    v["f6.coord.c"] = num(co["coeficientes"][0], 2)
    cpu = [f for f in filas_json if f["medida"] == "CPU" and not f["curva_sin_ajuste"]]
    v["f6.cpu.c1"] = num(min(f["cocientes_frente_al_ajuste"]["c1"] for f in cpu), 2)
    v["f6.cpu.c2"] = num(max(f["cocientes_frente_al_ajuste"]["c2"] for f in cpu), 2)

    # 6.3 tiempo real en la T4
    t = cargar_resultado("fase7_tiempo")
    d, p = t["datos"], t["parametros"]
    a, b = d["ajuste_a_mas_b_n"]["a"], d["ajuste_a_mas_b_n"]["b"]
    filas = []
    for n, s in zip(d["n"], d["segundos_medios"]):
        ms = [m["segundos"] for m in d["mediciones"] if m["n"] == n]
        filas.append(f"| {num(n)} | {num(len(ms))} | {num(s, 1)} [{num(min(ms), 1)}; {num(max(ms), 1)}] | "
                     f"{num(a + b * n, 1)} | {num(s / (a + b * n), 3)} | {num(s / n, 2)} |")
    v["tabla.tiempo_t4"] = "\n".join(filas)
    coc = [s / (a + b * n) for n, s in zip(d["n"], d["segundos_medios"])]
    v.update({"t4.n_min": num(min(d["n"])), "t4.n_max": num(max(d["n"])), "t4.tamanos": num(len(d["n"])),
              "t4.ns": ", ".join(num(x) for x in d["n"]),
              "t4.mediciones": num(len(d["mediciones"])), "t4.consultas": num(p["consultas"]),
              "t4.configs": num(len({str(m["config"]) for m in d["mediciones"]})),
              "t4.pend": num(d["pendiente_loglog"], 2), "t4.coc_min": num(min(coc), 3), "t4.coc_max": num(max(coc), 3),
              "t4.gpu": t["metadatos"]["hardware"]["gpu"], "t4.a_frac_n100": pct(a / (a + b * 100)),
              "t4.spc_n_min": num(d["segundos_medios"][0] / d["n"][0], 2)})

    # 6.4 costo fijo
    c = cargar_resultado("fase8_costo_fijo")["datos"]
    sh = c["successive_halving"]
    filas = []
    for x in sh["filas"]:
        marca = " (plan)" if x["del_plan"] else ""
        ext = "*" if x["primera_ronda_extrapolada"] else ""
        filas.append(f"| {num(x['n0'])}{ext}{marca} | {num(x['evaluaciones'])} | {num(x['consultas'])} | "
                     f"{num(x['segundos_predichos'] / 3600, 1)} | {num(x['segundos_por_consulta'], 2)} | "
                     f"{pct(x['fraccion_consultas_frente_a_completo'], 1)} | {pct(x['fraccion_tiempo_frente_a_completo'], 1)} | "
                     f"{pct(x['fraccion_del_tiempo_en_costo_fijo'])} |")
    v["tabla.costo_fijo"] = "\n".join(filas)
    plan = next(x for x in sh["filas"] if x["del_plan"])
    v.update({"cf.vecinos": num(sh["vecinos"]), "cf.completo_q": num(sh["consultas_completo"]),
              "cf.completo_h": num(sh["segundos_completo"] / 3600, 1), "cf.plan_n0": num(plan["n0"]),
              "cf.plan_q": pct(plan["fraccion_consultas_frente_a_completo"], 1),
              "cf.plan_t": pct(plan["fraccion_tiempo_frente_a_completo"], 1),
              "cf.plan_fijo": pct(plan["fraccion_del_tiempo_en_costo_fijo"]),
              "cf.plan_spc": num(plan["segundos_por_consulta"], 2), "cf.plan_evals": num(plan["evaluaciones"])})
    filas = []
    for x in c["sesiones"]:
        pred = (f"{num(x['segundos_predichos'] / 3600, 2)} h (observado/predicho {num(x['cociente_observado_predicho'], 2)})"
                if "segundos_predichos" in x else "—")
        filas.append(f"| {num(x['sesion'])} | {x['paso']} | {num(x['consultas_nuevas'])} | {num(x['segundos'] / 3600, 2)} | "
                     f"{num(x['segundos_por_consulta'], 2)} | {pred} |")
    v["tabla.sesiones"] = "\n".join(filas)
    s6 = next(x for x in c["sesiones"] if x["sesion"] == 6)
    s7 = next(x for x in c["sesiones"] if "segundos_predichos" in x)
    est = [x["segundos_por_consulta"] for x in c["sesiones"] if x["paso"] == "estrategia"]
    v.update({"cf.s6.segundos": num(c["sesion_6_segundos_medidos_en_codigo"]), "cf.s6.consultas": num(c["sesion_6_consultas_nuevas"]),
              "cf.s6.spc": num(s6["segundos_por_consulta"], 2), "cf.est.spc_min": num(min(est), 2),
              "cf.est.spc_max": num(max(est), 2), "cf.s7.coc": num(s7["cociente_observado_predicho"], 2),
              "cf.s7.sesion": num(s7["sesion"]), "cf.s6.sesion": num(s6["sesion"]), "cf.est.num": num(len(est))})
    assert min(est) > cargar_resultado("fase7_tiempo")["datos"]["segundos_por_consulta_n100"]
    # «En casi todas las filas, la desviación mayor está en el tamaño más pequeño; la excepción es coordenadas frente a m.»
    excep = []
    for f in filas_json:
        if f["medida"] != "CPU" or f["curva_sin_ajuste"]:
            continue
        cs = [abs(x["cociente"] - 1) for x in f["cocientes_frente_al_ajuste"]["filas"]]
        if cs.index(max(cs)) != 0:
            excep.append((f["algoritmo"], f["dimension"]))
    assert sorted(excep) == [("coordenadas", "m"), ("coordenadas", "n"), ("successive_halving", "n")], excep
    n_cpu = sum(1 for f in filas_json if f["medida"] == "CPU" and not f["curva_sin_ajuste"])
    v.update({"f6.cpu.filas": num(n_cpu), "f6.cpu.primero": num(n_cpu - len(excep)), "f6.cpu.otras": num(len(excep))})
    sh_filas = [x for x in sh["filas"]]
    assert all(a["fraccion_tiempo_frente_a_completo"] < b["fraccion_tiempo_frente_a_completo"] for a, b in zip(sh_filas, sh_filas[1:]))
    gap = [x["fraccion_tiempo_frente_a_completo"] / x["fraccion_consultas_frente_a_completo"] for x in sh_filas]
    assert gap == sorted(gap, reverse=True)
    return v


# ---------------------------------------------------------------- capítulo 7

RANURAS = ("rol", "estrategia", "formato", "estilo", "cierre")
METODOS_7 = [("algoritmo3", "Algoritmo 3 (original)"), ("algoritmo3_sin_poda", "Algoritmo 3 sin poda"),
             ("algoritmo3_poda_instancias", "Algoritmo 3, poda por instancias"),
             ("reinicios", "Reinicios del Algoritmo 3"), ("reinicios_sin_poda", "Reinicios sin poda"),
             ("recocido", "Recocido simulado"), ("recocido_inicio_azar", "Recocido, inicio al azar"),
             ("azar", "Configuraciones al azar (control)"), ("uniforme", "Reparto uniforme"),
             ("successive_halving", "Successive Halving"), ("ucb1", "UCB1")]


def rutas_raiz():
    from oraculo_ada import rutas
    return rutas.RAIZ


def _cfg(c):
    return "(" + ", ".join(str(c[r]) for r in RANURAS) + ")"


def _validacion_impresa(ruta):
    """Precisión de validación que imprimió un notebook de evaluación guardado con salidas (regla 18)."""
    import json
    import re
    from oraculo_ada import rutas
    nb = json.loads((rutas.RAIZ / ruta).read_text(encoding="utf-8"))
    for celda in nb["cells"]:
        for salida in celda.get("outputs", []):
            m = re.search(r"validación: ([\d.]+)%\s+\((\d+) inst\)", "".join(salida.get("text", [])))
            if m:
                return float(m.group(1)), int(m.group(2))
    raise AssertionError(f"{ruta}: no tiene la salida de la validación")


def _descargas(ruta):
    """Descargas del Hub («Fetching N files») y aviso de `kernels` en las salidas guardadas de un notebook."""
    import json
    import re
    from oraculo_ada import rutas
    nb = json.loads((rutas.RAIZ / ruta).read_text(encoding="utf-8"))
    texto = ""
    for celda in nb["cells"]:
        for salida in celda.get("outputs", []):
            texto += "".join(salida.get("text", [])) + json.dumps(salida.get("data", {}), ensure_ascii=False)
    return ({int(x) for x in re.findall(r"Fetching (\d+) files", texto)}, "kernels-community/activation" in texto,
            re.findall(r"'transformers': '([\d.]+)'|\"transformers\": \"([\d.]+)\"", texto))


def valores_capitulo_7():
    v = {}
    # ---- 7.1 entorno y a4cd966
    f0 = cargar_resultado("fase0_verificacion_cache")
    A, B = f0["A_registro_vs_cache_t4"], f0["B_recalificacion"]
    dist = B["distintos_por_restriccion"]
    prep = cargar_resultado("fase7_preparar")
    assert prep["datos"]["veredictos_distintos"] == prep["datos"]["esperados_fase0"] == B["veredictos_distintos"]
    v.update({"a4.salidas": num(B["salidas_recalificadas"]), "a4.distintos": num(B["veredictos_distintos"]),
              "a4.por_restriccion": " y ".join(f"{num(c)} de `{r}`" for r, c in dist.items()),
              "a4.instancias": num(len(B["instancias_afectadas"])),
              "a4.filas": num(len(B["filas_registro_que_cambian"])), "a4.filas_total": num(A["filas_registro"]),
              "a4.mejor_antes": pct(B["mejor_fila_t4"]["precision"]), "a4.mejor_despues": pct(B["mejor_fila_recalificada"]["precision"]),
              "a4.val": f"{num(B['validacion_final']['aciertos'])} de {num(B['validacion_final']['instancias'])}",
              "a4.libro": num(prep["datos"]["consultas_en_libro"])})
    assert A["validacion_final"] == B["validacion_final"] and B["mejor_fila_t4"]["paso"] == B["mejor_fila_recalificada"]["paso"]

    r0 = cargar_resultado("fase0_resumen")
    cs = r0["configuraciones"]
    v.update({"hw.local": r0["hardware_local"].replace("NVIDIA GeForce ", ""),
              "hw.identicas": num(sum(c["efecto_hardware"]["salidas_texto_identicas"] for c in cs)),
              "hw.respuestas": num(sum(c["instancias"] for c in cs)), "hw.configs": num(len(cs)),
              "hw.max_veredictos": num(r0["ruido_de_medicion_por_hardware"]["maximo_instancias_distintas"])})
    assert sum(c["efecto_hardware"]["salidas_texto_identicas"] for c in cs) < sum(c["instancias"] for c in cs)
    plan = cargar_resultado("fase7_plan")
    hw = prep["metadatos"]["hardware"]
    v["f7.modelo"] = f"`{f0['parametros']['modelo']}`"
    v.update({"f7.gpu": hw["gpu"], "f7.torch": hw["torch"], "f7.lote": num(plan["modelo"]["lote"]),
              "f7.plan_fecha": "22 de noviembre de 2026"})
    assert plan["fecha"].startswith("2026-11-22")

    # consultas por paso: libro y caché (Verificar), sesiones de la bitácora
    ver = cargar_resultado("fase7_verificacion")["datos"]
    pend, est = cargar_resultado("fase7_pendiente"), cargar_resultado("fase7_estrategia")
    ent, sub = cargar_resultado("fase7_entrega"), cargar_resultado("fase7_subespacio")
    pasos = plan["pasos"]
    c_pend = pend["datos"]["consultas_nuevas_sesion"] + pend["datos"]["consultas_nuevas_sesiones_previas"]
    c_est = est["datos"]["consultas_nuevas_sesion"] + est["datos"]["consultas_nuevas_sesiones_previas"]
    c_ent = ent["datos"]["validacion"]["instancias"]
    c_sub = ver["consultas_por_paso"]["subespacio"]["consultas_gastadas"]
    libro0 = prep["datos"]["consultas_en_libro"]
    # el libro cuadra paso por paso: preparar + pendiente + estrategia + entrega + subespacio
    assert ver["consultas_por_paso"]["estrategia"]["libro_al_empezar"] == libro0 + c_pend
    assert ver["consultas_por_paso"]["subespacio"]["libro_al_empezar"] == libro0 + c_pend + c_est + c_ent
    assert ver["consultas_en_libro"] == ver["cache"]["respuestas"] == libro0 + c_pend + c_est + c_ent + c_sub
    assert ver["consultas_del_libro_que_no_estaban_en_el_cache"] == 0
    assert ver["cache"]["vacias_o_menos_de_5_caracteres"] == 0 and ver["cache"]["con_texto_de_error"] == 0
    st = cargar_resultado("fase7_sesiones_transcritas")["datos"]
    tr = st["numeracion"]["sesiones_con_bitacora"]
    assert min(s["sesion"] for s in tr) == len(st["extraido_de_los_notebooks"]) + 1
    n_ses = max(s["sesion"] for s in tr)
    filas = [("(a) Tiempo frente a n", "costo por consulta y crecimiento con n (Sección 6.3)", pasos["tiempo"]["tope"],
              pasos["tiempo"]["consultas"], "caché propio, vacío en cada medición"),
             ("(b) Paso pendiente", "completar el camino del Algoritmo 3 (Sección 7.2)", pasos["pendiente"]["tope"], c_pend, "caché principal"),
             ("(c) Estrategia", "dos ranuras con filtro por Successive Halving (Sección 7.3)", pasos["estrategia"]["tope"], c_est, "caché principal"),
             ("Entrega", "validación de la nueva configuración (Sección 7.6)", pasos["entrega"]["tope"], c_ent, "caché principal"),
             ("(d) Subespacio", "óptimo exacto y comparación de algoritmos (Sección 7.4)", pasos["subespacio"]["tope"], c_sub, "caché principal")]
    assert c_pend <= pasos["pendiente"]["tope"] and c_est <= pasos["estrategia"]["tope"] and c_sub == pasos["subespacio"]["tope"]
    v["tabla.f7_pasos"] = "\n".join(f"| {a} | {b} | {num(t)} | {num(c)} | {d} |" for a, b, t, c, d in filas)
    v.update({"f7.c_pend": num(c_pend), "f7.c_est": num(c_est), "f7.c_ent": num(c_ent), "f7.c_sub": num(c_sub),
              "f7.libro_final": num(ver["consultas_en_libro"]), "f7.nuevas_principal": num(ver["consultas_en_libro"] - libro0),
              "f7.sesiones": num(n_ses), "f7.tope_est": num(pasos["estrategia"]["tope"]),
              "f7.libro_sub": num(ver["consultas_por_paso"]["subespacio"]["libro_al_empezar"])})

    # ---- 7.2 paso pendiente
    pd_ = pend["datos"]
    nueva = [r for r in pd_["registro"] if r["consultas_nuevas"]]
    assert len(nueva) == 1
    nueva = nueva[0]
    assert nueva["precision"] < nueva["precision_base"] and pd_["convergio"]
    a4p = cargar_resultado("fase2_coordenadas_reproduccion")["datos"]["veredictos_a4cd966"]["primera_evaluacion_distinta"]
    assert a4p["paso"] == nueva["paso"], "el paso pendiente es la evaluación que faltaba en la reproducción con a4cd966"
    mov = pd_["movimientos"]
    camino = [pct(mov[0]["precision_antes"])] + [f"{m_['ranura']} = {m_['a']}: {pct(m_['precision_despues'])}" for m_ in mov]
    v.update({"pend.config": _cfg(nueva["config"]), "pend.precision": pct(nueva["precision"]),
              "pend.base": pct(nueva["precision_base"]), "pend.paso": num(nueva["paso"]), "pend.fase": nueva["fase"],
              "pend.evaluaciones": num(pd_["evaluaciones"]), "pend.pasadas": num(pd_["pasadas"]),
              "pend.final": _cfg(pd_["mejor_config"]), "pend.final_precision": pct(pd_["mejor_precision"]),
              "pend.inicio": pct(mov[0]["precision_antes"]),
              "pend.camino": " → ".join(camino), "pend.segundos": num(nueva["segundos"])})
    assert pct(pd_["mejor_precision"]) == pct(prep["datos"]["precision_configuracion_actual"])

    # ---- 7.3 estrategia
    h = est["datos"]["historia"]
    f1, c2, f2 = h[1], h[2], h[3]
    assert f1["adoptado"] and not f2["adoptado"] and c2["config"] == f1["ganador"] and est["datos"]["completo"]
    assert f2["precision_ganador"] < c2["precision"] and est["datos"]["mejor_config"] == f1["ganador"]
    assert c2["precision"] == f1["precision_ganador"]
    v.update({"est.inicio": _cfg(h[0]["config"]), "est.inicio_p": pct(h[0]["precision"]),
              "est.vecinos": num(f1["vecinos"]), "est.rondas": num(f1["rondas_sh"]),
              "est.g1": _cfg(f1["ganador"]), "est.g1_p": pct(f1["precision_ganador"]),
              "est.g2": _cfg(f2["ganador"]), "est.g2_p": pct(f2["precision_ganador"]),
              "est.mejor": _cfg(est["datos"]["mejor_config"]), "est.mejor_p": pct(est["datos"]["mejor_precision"]),
              "est.estimadas": est["parametros"]["consultas_estimadas"].replace("media ≈ ", "una media de unas ").replace(", percentil 90 ≈ ", " y un percentil 90 de unas ").replace(" (Fase 5, casos calibrados)", ""),
              "est.sesiones": num(sum(1 for s in tr if s["paso"] == "estrategia")
                                  + sum(1 for s in st["extraido_de_los_notebooks"] if "estrategia" in s))})
    # cambios respecto del inicio: ranuras que difieren
    import re
    m_n0 = re.search(r"n0 = (\d+), hasta (\d+) rondas", est["parametros"]["estrategia"])
    v.update({"est.n0": m_n0.group(1), "est.max_filtros": m_n0.group(2)})
    assert int(m_n0.group(2)) == sum(1 for x in h if x["etapa"].startswith("filtro"))
    dif = [r for r in RANURAS if f1["ganador"][r] != h[0]["config"][r]]
    v["est.ranuras_cambiadas"] = " y ".join(f"`{r}` ({h[0]['config'][r]} → {f1['ganador'][r]})" for r in dif)
    assert len(dif) == 2

    # ---- 7.4 subespacio
    an = cargar_resultado("fase7_subespacio_analisis")["datos"]
    sd = sub["datos"]
    a3 = an["algoritmo3"]
    opt = an["optimo"]
    no_glob = [o for o in an["optimos_locales"] if o["precision"] < opt]
    assert len(no_glob) == 1 and len(an["optimas"]) == 2
    dif_opt = [r for r in RANURAS if an["optimas"][0][r] != an["optimas"][1][r]]
    vec_mejor = [x for x in a3["vecinos_del_final"] if x["precision"] > a3["precision_final"]]
    assert len(vec_mejor) == 1 and a3["vecinos_mejores_no_tomados"] == [f"{vec_mejor[0]['ranura']} = {vec_mejor[0]['a']}"]
    assert all(a3["esa_opcion_fue_podada_en_todos_los_escenarios"].values()) and a3["convergio_en_todos_los_escenarios"]
    var = cargar_resultado("fase7_variantes")["datos"]
    cam = var["camino_algoritmo3"]
    vm = vec_mejor[0]
    motivo = cam["descartadas"][vm["ranura"]][str(vm["a"])]
    # dónde se podó: la configuración del registro con esa opción que no mejoró
    podada = [r for r in cam["registro"] if r["config"][vm["ranura"]] == vm["a"] and r["ranura_probada"] == vm["ranura"]]
    assert len(podada) == 1 and podada[0]["precision"] < podada[0]["precision_base"]
    base_poda = dict(podada[0]["config"]); base_poda[vm["ranura"]] = podada[0]["opcion_base"]
    sp = an["algoritmo3_sin_poda"]["desde_el_mismo_inicio"]
    ef = an["efecto_principal_puntos"]
    mayor = max(ef, key=lambda k: abs(ef[k]))
    inter = an["interacciones_puntos"]
    orden_i = sorted(inter, key=lambda k: -abs(inter[k]["interaccion"]))
    fxc = inter["formato×cierre"]
    mu = an["muestreo_al_azar_sin_reposicion"]
    k_a3 = str(a3["configuraciones_evaluadas"])
    assert mu[k_a3]["regret_esperado"] < opt - a3["precision_final"]
    assert sub["semilla"]["permutaciones"] == "1 a 100"
    v["sub.perms"] = num(int(sub["semilla"]["permutaciones"].split(" a ")[1]))
    v.update({"sub.semilla": num(sub["semilla"]["subespacio"]), "sub.C": num(len(sd["precision_por_configuracion"])),
              "sub.opciones": "; ".join(f"`{r}` ∈ {{{', '.join(str(x) for x in sd['opciones'][r])}}}" for r in RANURAS),
              "sub.optimo": pct(opt), "sub.optimas": " y ".join(_cfg(o) for o in an["optimas"]),
              "sub.optimas_difieren": ", ".join(f"`{r}`" for r in dif_opt), "sub.media": pct(an["precision_media"], 1),
              "sub.local": _cfg(no_glob[0]["config"]), "sub.local_p": pct(no_glob[0]["precision"]),
              "sub.a3.inicio": _cfg(a3["inicio"]), "sub.a3.inicio_p": pct(a3["precision_inicio"]),
              "sub.a3.final": _cfg(a3["final"]), "sub.a3.final_p": pct(a3["precision_final"]),
              "sub.a3.evaluadas": num(a3["configuraciones_evaluadas"]), "sub.a3.consultas": num(a3["consultas"]),
              "sub.a3.regret": _pts(opt - a3["precision_final"], 0),
              "sub.a3.orden": ", ".join(f"`{x}`" for x in cam["orden"]),
              "sub.vec": f"`{vm['ranura']}` = {vm['a']}", "sub.vec_p": pct(vm["precision"]),
              "sub.poda_en": _cfg(podada[0]["config"]), "sub.poda_en_p": pct(podada[0]["precision"]),
              "sub.poda_base": _cfg(base_poda), "sub.poda_base_p": pct(podada[0]["precision_base"]),
              "sub.poda_motivo": f"`{motivo}`", "sub.escenarios": num(a3["escenarios_de_poda_compatibles"]),
              "sub.sp.ordenes": num(sp["ordenes"]), "sub.sp.frac": pct(sp["fraccion_llega_al_optimo"], 1),
              "sub.sp.evaluadas": num(sp["evaluadas_media"], 1),
              "sub.ef.mayor": f"`{mayor.split(' ')[0]}`", "sub.ef.mayor_pts": _pts(ef[mayor] / 100, 1),
              "sub.int1": orden_i[0].replace("×", " × "), "sub.int1_pts": _pts(inter[orden_i[0]]["interaccion"] / 100, 2),
              "sub.int2": orden_i[1].replace("×", " × "), "sub.int2_pts": _pts(inter[orden_i[1]]["interaccion"] / 100, 2),
              "sub.fxc_2": _pts(fxc["efecto_p_segun_q"][0] / 100, 3), "sub.fxc_3": _pts(fxc["efecto_p_segun_q"][1] / 100, 3),
              "sub.azar_k": num(int(k_a3)), "sub.azar_regret": _pts(mu[k_a3]["regret_esperado"], 2),
              "sub.azar_prob": pct(mu[k_a3]["prob_elegir_mejor"])})
    assert orden_i[1] == "formato×cierre" and mayor.startswith("cierre")
    # tabla de heurísticas en el subespacio (100 permutaciones)
    hs = an["heuristicas"]
    filas = [f"| Fuerza bruta | {num(a3['consultas_fuerza_bruta'])} | {pct(opt, 2)} | {_pts(0, 2)} | {pct(1)} |",
             f"| Algoritmo 3 (una corrida) | {num(a3['consultas'])} | {pct(a3['precision_final'], 2)} | {_pts(opt - a3['precision_final'], 2)} | {pct(0)} |"]
    for kk in ("1", "7", "16"):
        x = mu[kk]
        filas.append(f"| Azar, {num(int(kk))} {'configuración' if kk == '1' else 'configuraciones'} (esperanza exacta) | {num(x['consultas'])} | "
                     f"{pct(x['precision_esperada'], 2)} | {_pts(x['regret_esperado'], 2)} | {pct(x['prob_elegir_mejor'])} |")
    for n0 in (1, 2, 4):
        x = hs[f"successive_halving_n0_{n0}"]
        filas.append(f"| Successive Halving, n₀ = {n0} | {num(x['consultas'])} | {pct(opt - x['regret_medio'], 2)} | "
                     f"{_pts(x['regret_medio'], 2)} | {pct(x['prob_elegir_mejor'])} |")
    for met, nom in (("uniforme", "Reparto uniforme"), ("ucb1", "UCB1")):
        for Bv in (64, 128, 256, 512, 1024):
            x = hs[f"{met}_B{Bv}"]
            filas.append(f"| {nom}, B = {num(Bv)} | {num(Bv)} | {pct(opt - x['regret_medio'], 2)} | "
                         f"{_pts(x['regret_medio'], 2)} | {pct(x['prob_elegir_mejor'])} |")
    v["tabla.subespacio"] = "\n".join(filas)
    assert a3["consultas_fuerza_bruta"] == len(sd["precision_por_configuracion"]) * 100
    # SH usa menos consultas que el Algoritmo 3 en los tres n0; con n0 = 2 y 4 tiene menor regret, con n0 = 1 mayor
    assert all(hs[f"successive_halving_n0_{n0}"]["consultas"] < a3["consultas"] for n0 in (1, 2, 4))
    assert all(hs[f"successive_halving_n0_{n0}"]["regret_medio"] < opt - a3["precision_final"] for n0 in (2, 4))
    assert hs["successive_halving_n0_1"]["regret_medio"] > opt - a3["precision_final"]

    # ---- 7.5 variantes en la tabla real y temperatura
    he = var["heuristicas"]
    Bs = sorted({x["B"] for x in he.values()})
    filas = []
    for met, nom in METODOS_7:
        celdas = []
        for Bv in Bs:
            x = he[f"{met}|B={Bv}"]
            celdas.append(f"{_pts(x['regret_medio'], 2)} ({pct(x['prob_elegir_mejor'])})")
        filas.append(f"| {nom} | {num(he[f'{met}|B={Bs[0]}']['repeticiones'])} | " + " | ".join(celdas) + " |")
    v["tabla.variantes_real"] = "\n".join(filas)
    v.update({f"vr.B{i}": num(b) for i, b in enumerate(Bs)})
    reg = {Bv: {met: he[f"{met}|B={Bv}"]["regret_medio"] for met, _ in METODOS_7} for Bv in Bs}
    # afirmaciones del texto
    for Bv in Bs[:2]:
        assert min(reg[Bv], key=reg[Bv].get) == "successive_halving", (Bv, reg[Bv])
        assert reg[Bv]["recocido"] < reg[Bv]["algoritmo3"]
    assert reg[Bs[2]]["recocido"] < reg[Bs[2]]["algoritmo3"]
    mejores_que_azar = [met for met in reg[Bs[0]] if reg[Bs[0]][met] < reg[Bs[0]]["azar"]]
    assert mejores_que_azar == ["successive_halving"], mejores_que_azar
    sp1 = he[f"algoritmo3_sin_poda|B={Bs[-1]}"]
    assert math.isclose(sp1["precision_media"], no_glob[0]["precision"])
    v.update({"vr.sin_poda_p": pct(sp1["precision_media"]), "vr.reps": num(he[f"recocido|B={Bs[0]}"]["repeticiones"]),
              "vr.cotas_raiz": pct(var["cotas_raiz"])})
    for orden in ("indice", "cota"):
        x = var["exactos"][f"backtracking|{orden}|C"]
        assert math.isclose(x["precision"], opt)
        v.update({f"vr.bt.{orden}.hojas": num(x["hojas_evaluadas"]), f"vr.bt.{orden}.hojas_frac": pct(x["fraccion_hojas"], 2),
                  f"vr.bt.{orden}.consultas": num(x["consultas_cobradas"]), f"vr.bt.{orden}.nodos": num(x["nodos_explorados"]),
                  f"vr.bt.{orden}.nodos_peor": num(x["nodos_peor_caso"]), f"vr.bt.hojas_peor": num(x["hojas_peor_caso"])})
    tp = cargar_resultado("fase7_temperatura")
    td = tp["datos"]
    assert td["consultas_nuevas_analisis"] == 0 and not td["supera_margen_de_entrega"]
    v.update({"temp7.p0": pct(td["precision"]["0.0"]), "temp7.p3": pct(td["precision"]["0.3"]), "temp7.p7": pct(td["precision"]["0.7"]),
              "temp7.solo0_3": num(td["comparacion_con_0"]["0.3"]["pasan_solo_con_0"]),
              "temp7.solot_3": num(td["comparacion_con_0"]["0.3"]["pasan_solo_con_t"]),
              "temp7.solo0_7": num(td["comparacion_con_0"]["0.7"]["pasan_solo_con_0"]),
              "temp7.solot_7": num(td["comparacion_con_0"]["0.7"]["pasan_solo_con_t"]),
              "temp7.p_3": num(td["comparacion_con_0"]["0.3"]["p_mcnemar_exacta"], 3),
              "temp7.p_7": num(td["comparacion_con_0"]["0.7"]["p_mcnemar_exacta"], 3),
              "temp7.umbral": pct(td["precision"]["0.0"] + MARGEN_ENTREGA)})
    assert max(td["precision"]["0.3"], td["precision"]["0.7"]) < td["precision"]["0.0"]

    # ---- 7.6 entrega y validación
    ed = ent["datos"]
    assert ed["cambia"] and ed["precision_nueva"] - ed["actual"] >= MARGEN_ENTREGA - 1e-9
    assert ed["nueva"] == est["datos"]["mejor_config"]
    import json
    from oraculo_ada import rutas
    entrega = json.loads((rutas.RAIZ / "entrega.json").read_text(encoding="utf-8"))
    assert entrega["config"] == ed["nueva"]
    val = ed["validacion"]
    d1 = cargar_resultado("fase7_diagnostico_validacion_transformers-5_24_1")["datos"]["comparacion_con_el_paso_entrega"]
    d2 = cargar_resultado("fase7_diagnostico_validacion_transformers-5_25_0")["datos"]["comparacion_con_el_paso_entrega"]
    assert d1["aciertos"]["referencia"] == d2["aciertos"]["referencia"] == val["aciertos"]
    assert d1["mismo_texto"] == d1["instancias"] and d1["aciertos"]["nuevo"] == val["aciertos"]
    assert d2["mismo_texto_veredicto_distinto"] == 0 and len(d2["cambian_de_veredicto"]) == 1
    otra = [x for x in d2["diferencias"] if not x["mismo_veredicto"] and x["id"] not in d2["cambian_de_veredicto"]]
    assert len(otra) == 1 and otra[0]["aprobada"]["referencia"] == otra[0]["aprobada"]["nuevo"] == 0
    p_fij, n_fij = _validacion_impresa("notebooks/notebook_evaluacion.ipynb")
    p_sin, n_sin = _validacion_impresa("notebooks/ejecuciones/notebook_evaluacion_2026-12-02_sin_versiones_fijadas.ipynb")
    assert n_fij == n_sin == val["instancias"]
    assert math.isclose(p_fij, round(100 * val["aciertos"] / val["instancias"], 1))
    assert math.isclose(p_sin, round(100 * d2["aciertos"]["nuevo"] / d2["instancias"], 1))
    v.update({"ent.actual": pct(ed["actual"]), "ent.nueva": pct(ed["precision_nueva"]),
              "ent.dif": _pts(ed["precision_nueva"] - ed["actual"], 0), "ent.config": _cfg(ed["nueva"]),
              "ent.temp": num(ed["nueva"]["temperatura"], 1), "ent.semana": num(entrega["semana"]),
              "ent.semana_prop": num(ed["propuesta"]["semana"]),
              "ent.val": f"{num(val['aciertos'])}/{num(val['instancias'])}", "ent.val_p": pct(val["precision"], 1),
              "ent.val_ant": f"{num(B['validacion_final']['aciertos'])}/{num(B['validacion_final']['instancias'])}",
              "ent.val_ant_p": pct(B["validacion_final"]["precision"], 1),
              "diag.val2": f"{num(d2['aciertos']['nuevo'])}/{num(d2['instancias'])}",
              "diag.val2_p": pct(d2["aciertos"]["nuevo"] / d2["instancias"], 1),
              "diag.textos": num(d2["texto_distinto"]), "diag.veredictos": num(d2["texto_distinto_veredicto_distinto"]),
              "diag.cambia_id": d2["cambian_de_veredicto"][0], "diag.otra_id": otra[0]["id"],
              "diag.otra_de": f"`{otra[0]['violo']['referencia']}`", "diag.otra_a": f"`{otra[0]['violo']['nuevo']}`",
              "diag.consultas": num(2 * val["instancias"])})
    versiones = sorted(cargar_resultado("fase7_diagnostico_validacion_plan")["corridas"])
    assert versiones == ["transformers-5.24.1", "transformers-5.25.0"]
    v.update({"diag.v1": versiones[0].split("-")[1], "diag.v2": versiones[1].split("-")[1]})
    # Trazas de la versión de transformers en la sesión del subespacio (que no la registró)
    EJ = "notebooks/ejecuciones/"
    sub_d, sub_k, sub_v = _descargas(EJ + "lanzador_fase7_2026-12-01_subespacio.ipynb")
    d25_d, d25_k, d25_v = _descargas(EJ + "diagnostico_validacion_2026-12-03_transformers-5.25.0.ipynb")
    ev_d, ev_k, ev_v = _descargas("notebooks/notebook_evaluacion.ipynb")
    sin_d, _, _ = _descargas(EJ + "notebook_evaluacion_2026-12-02_sin_versiones_fijadas.ipynb")
    extra = d25_d - ev_d
    assert not sub_v and d25_k and not sub_k and extra and extra <= sub_d and extra <= sin_d
    assert any(versiones[1].split("-")[1] in x for x in d25_v) and any(versiones[0].split("-")[1] in x for x in ev_v)
    ses = sorted(int(f.stem.rsplit("sesion", 1)[1]) for f in (rutas_raiz() / EJ).glob("lanzador_fase7_sesion*.ipynb"))
    for s_ in ses:
        assert _descargas(EJ + f"lanzador_fase7_sesion{s_}.ipynb")[0] == ev_d, s_
    assert ses == list(range(ses[0], ses[-1] + 1))
    # Sesión del paso pendiente (b): su celda no descarga nada (el modelo ya estaba en la caché del Hub de la
    # sesión); la única descarga de la sesión es la del paso (a), que generó respuestas con la misma instalación.
    import json as _json
    import re as _re
    ses_pend = 1
    nb = _json.loads((rutas_raiz() / EJ / f"lanzador_fase7_sesion{ses_pend}.ipynb").read_text(encoding="utf-8"))
    celdas = [("".join(c.get("source", [])), "".join("".join(o.get("text", [])) + _json.dumps(o.get("data", {}))
                                                    for o in c.get("outputs", []))) for c in nb["cells"] if c["cell_type"] == "code"]
    i_a = next(i for i, (s, _) in enumerate(celdas) if "fase7.py tiempo --confirmar" in s)
    i_b = next(i for i, (s, _) in enumerate(celdas) if "fase7.py pendiente --confirmar" in s)
    assert i_a < i_b and "completo" in celdas[i_b][1] and "Fetching" not in celdas[i_b][1]
    assert {int(x) for x in _re.findall(r"Fetching (\d+) files", celdas[i_a][1])} == ev_d
    assert sum("pip install" in s for s, _ in celdas) == 1 and ses_pend in ses
    v["kern.s_pend"] = num(ses_pend)
    v.update({"kern.extra": " y ".join(f"«Fetching {x} files»" for x in sorted(extra)),
              "kern.base": " ".join(f"«Fetching {x} files»" for x in sorted(ev_d)),
              "kern.sesiones": f"{num(ses[0])} a {num(ses[-1])}"})
    temps = sorted(td["precision"], key=float)
    v.update({"temp7.t3": num(float(temps[1]), 1), "temp7.t7": num(float(temps[2]), 1)})
    return v


# ---------------------------------------------------------------- capítulos 8 a 10

def valores_capitulos_8_a_10():
    v = {}
    t24, t28 = _techo("calibracion_sintetico"), _techo("calibracion_sintetico_28")
    ent = cargar_resultado("fase7_entrega")["datos"]
    p = round(100 * ent["precision_nueva"])
    assert t24 < t28 and p < t24
    v.update({"techo.min": f"{t24} %", "techo.max": f"{t28} %", "techo.rango": f"{t24} a {t28} %", "techo.entre": f"{t24} y {t28} %",
              "techo.brecha_min": num(t24 - p), "techo.brecha_max": num(t28 - p)})
    est = cargar_resultado("fase7_estrategia")
    usadas = est["datos"]["consultas_nuevas_sesion"] + est["datos"]["consultas_nuevas_sesiones_previas"]
    v["est.usadas_frac"] = pct(usadas / est["parametros"]["tope"])
    return v


# ---------------------------------------------------------------- apéndices

# Dónde atiende la entrega final cada ítem de la retroalimentación (Apéndice E). El tema se lee de
# docs/correcciones_primera_entrega.md, §4; aquí solo se agrega el lugar.
RETRO_DONDE = {
    1: "Sección 2.2; Apéndice B (I13)", 2: "Secciones 2.4, 5.2, 5.5 y 5.6; Capítulo 7", 3: "Secciones 3.1 y 3.2",
    4: "Sección 3.3", 5: "Secciones 3.1 y 3.2", 6: "Secciones 5.3, 7.2 y 7.3; Apéndice A",
    7: "Secciones 5.7 y 7.1; Apéndice B (I14); manual técnico", 8: "Apéndice A; README",
    9: "Secciones 7.1 y 9.3; manual técnico", 10: "Manual técnico", 11: "Manual técnico; Apéndice A",
    12: "Sección 8.3 y Capítulo 9; manual técnico", 13: "Apéndice A (armado del informe desde `resultados/`)",
    14: "Sección 7.6", 15: "Sección 7.6; Apéndice A", 16: "Sección 7.3; Apéndice A",
    17: "Capítulo 7 y Sección 9.1", 18: "Apéndice A", 19: "Sección 7.6",
}
RETRO_CAMBIO = {1: "Cambio", 7: "Cambio"}


MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
         "noviembre", "diciembre"]


def _fecha(x):
    """«2026-11-29 00:57» → «29 de noviembre de 2026, 00:57»."""
    d, h = x.split(" ")
    a, m, dia = d.split("-")
    return f"{int(dia)} de {MESES[int(m) - 1]} de {a}, {h}"


def valores_apendices():
    import re
    v = {}
    # ---- Apéndice B: correcciones de la primera entrega
    r = cargar_resultado("fase2_coordenadas_reproduccion")["datos"]["veredictos_originales"]
    cat = cargar_resultado("fase8_datos")["datos"]["catalogo"]
    v["apb.frac"] = pct(r["configuraciones_distintas"] / cat["espacio_con_temperatura"], 3)

    # ---- Apéndice C: sesiones de la Fase 7 (libro de consultas)
    st = cargar_resultado("fase7_sesiones_transcritas")["datos"]
    ex, rep = st["extraido_de_los_notebooks"], st["reportado_por_el_autor"]
    libro0 = cargar_resultado("fase7_preparar")["datos"]["consultas_en_libro"]
    en_cache = rep["respuestas_en_cache_al_empezar_cada_sesion_y_al_final"]
    tr = st["numeracion"]["sesiones_con_bitacora"]
    assert len(en_cache) == len(ex) + 1 and en_cache[-1] == tr[0]["libro_al_empezar"]
    fin = rep["fin_de_cada_sesion"]
    filas, total = [], 0
    inicios = [libro0] + en_cache[1:]
    for i, e in enumerate(ex):
        nuevas = en_cache[i + 1] - inicios[i]
        total += nuevas
        cuando = re.search(r"\d+ de \w+ de \d{4}", fin[f"sesion_{i + 1}"]).group(0)
        pasos = "preparar, (a), (b) y (c)" if i == 0 else "(c)"
        como = ("detenida por el autor" if e["estrategia"]["termina_en_interrupcion_de_teclado"]
                else "cortada por Colab (límite de uso de GPU)")
        filas.append(f"| {num(i + 1)} | {cuando} (fin) | {pasos} | {num(nuevas)} | {como} | `{e['notebook']}` |")
    for s in tr:
        nuevas = s["consultas_nuevas_segun_libro"]
        total += nuevas
        pasos = {"estrategia": "(c)", "subespacio": "(d)"}[s["paso"]]
        if s["sesion"] == 6:
            pasos += " y entrega"
        como = "completa" if s["fin_registrado"] == "completo" else "sin fin registrado (corte)"
        evid = s["evidencia"]
        evid = f"`{evid}`" if evid.startswith("notebooks/") else "bitácora de Drive; sin copia del notebook"
        filas.append(f"| {num(s['sesion'])} | {_fecha(s['inicio_colombia'])} (inicio) | {pasos} | {num(nuevas)} | {como} | {evid} |")
    assert "entrega" in st["numeracion"]["nota_sesion_6"]
    ver = cargar_resultado("fase7_verificacion")["datos"]
    assert total == ver["consultas_en_libro"] - libro0, total
    v["tabla.sesiones_f7"] = "\n".join(filas)
    v.update({"apc.sesiones": num(len(ex) + len(tr)), "apc.notebooks": num(len(ex)), "apc.total": num(total),
              "apc.primera_bitacora": num(tr[0]["sesion"])})
    # la bitácora de Drive registra menos consultas que el libro en las sesiones cortadas sin fin
    bit = cargar_resultado("fase7_sesiones")
    menos = [s["sesion"] for s, b in zip(tr, bit) if b["consultas_nuevas"] < s["consultas_nuevas_segun_libro"]
             and b["paso"] == s["paso"]]
    sin_fin = [s["sesion"] for s in tr if s["fin_registrado"] is None]
    assert set(sin_fin) <= set(menos)
    v["apc.sin_fin"] = ", ".join(num(x) for x in sin_fin[:-1]) + f" y {num(sin_fin[-1])}"
    # Tabla de sesiones de 6.4 (bitácora) frente al libro: sesión 6 = estrategia + entrega (validación)
    t6 = next(s for s in tr if s["sesion"] == 6)
    b6 = next(x for x in cargar_resultado("fase8_costo_fijo")["datos"]["sesiones"] if x["sesion"] == 6)
    dif6 = t6["consultas_nuevas_segun_libro"] - b6["consultas_nuevas"]
    assert dif6 == cargar_resultado("fase8_datos")["datos"]["validacion"]["instancias"], dif6
    v.update({"ses.dif6": num(dif6), "ses.libro6": num(t6["consultas_nuevas_segun_libro"])})

    # ---- Apéndice E: trazabilidad de los 19 ítems
    texto = (rutas_raiz() / "docs" / "correcciones_primera_entrega.md").read_text(encoding="utf-8")
    seccion = texto.split("## 4.")[1]
    items = re.findall(r"^\| (\d+) \| ([^|]+?) \|", seccion, re.MULTILINE)
    assert [int(i) for i, _ in items] == list(range(1, 20)) and set(RETRO_DONDE) == set(range(1, 20))
    v["tabla.retro"] = "\n".join(f"| {i} | {tema.strip()} | {RETRO_CAMBIO.get(int(i), 'Mantener')} | {RETRO_DONDE[int(i)]} |"
                                 for i, tema in items)
    v["ape.items"] = num(len(items))
    return v


# ---------------------------------------------------------------- segunda entrega: piezas y controles (G1)

def _pendiente_loglog(xs, ys):
    lx, ly = [math.log(x) for x in xs], [math.log(y) for y in ys]
    mx, my = sum(lx) / len(lx), sum(ly) / len(ly)
    return sum((a - mx) * (b - my) for a, b in zip(lx, ly)) / sum((a - mx) ** 2 for a in lx)


def valores_g1():
    """Casos de control a–e de la guía de la segunda entrega y entregas por pieza (scripts/controles_g1.py)."""
    from oraculo_ada.algoritmos.successive_halving import costo_sh_impar
    v = {}
    plan = cargar_resultado("controles_g1_plan")
    a = cargar_resultado("control_a")["datos"]["reglas"]
    assert a["techo"]["consultas"] == a["piso"]["consultas"] == a["techo"]["formula"] == a["techo"]["esperado"]
    v.update({"g1.a.C": num(a["techo"]["espacio"]), "g1.a.Q": num(a["techo"]["consultas"]),
              "g1.a.rondas": num(a["techo"]["rondas"]), "g1.a.s": num(a["techo"]["segundos"], 1)})
    b = cargar_resultado("control_b")["datos"]["reglas"]
    for regla in ("piso", "techo"):
        assert b[regla]["consultas"] == b[regla]["formula"] == b[regla]["esperado"]
    f = costo_sh_impar(b["piso"]["espacio"], 1, 100, "piso")
    assert f["consultas"] == b["piso"]["consultas"]
    q, K, rho = f["q"], f["K"], f["rho"]
    v.update({"g1.b.C": num(b["piso"]["espacio"]), "g1.b.Q_piso": num(b["piso"]["consultas"]),
              "g1.b.Q_techo": num(b["techo"]["consultas"]),
              "g1.b.dif": num(b["techo"]["consultas"] - b["piso"]["consultas"]),
              "g1.b.rondas_piso": num(b["piso"]["rondas"]), "g1.b.rondas_techo": num(b["techo"]["rondas"]),
              "g1.b.s": num(b["piso"]["segundos"], 1), "g1.b.q": num(q), "g1.b.K": num(K), "g1.b.rho": num(rho),
              "g1.b.parte1": num(b["piso"]["espacio"] * rho), "g1.b.parte2": num(q * 100 * (2 ** (K - rho + 1) - 1)),
              "g1.b.ultimos_piso": num(b["piso"]["por_ronda"][-1][0]),
              "g1.b.ultimos_techo": ", ".join(num(s) for s, _ in b["techo"]["por_ronda"][-2:])})
    assert b["piso"]["espacio"] * rho + q * 100 * (2 ** (K - rho + 1) - 1) == b["piso"]["consultas"]
    c = cargar_resultado("control_c")["datos"]
    rc = plan["c"]["recocido"] if "c" in plan else cargar_resultado("control_c")["parametros"]["recocido"]
    v.update({"g1.c.aciertos": num(c["coordenadas"]["aciertos"]), "g1.c.evaluaciones": num(c["coordenadas"]["evaluaciones"]),
              "g1.c.consultas": num(c["coordenadas"]["consultas"]), "g1.c.semillas": num(c["recocido"]["semillas"]),
              "g1.c.llegan": num(c["recocido"]["llegan_al_optimo"]),
              "g1.c.consultas_rc": num(c["recocido"]["consultas_nuevas_medias"]),
              "g1.c.mediana_prop": num(c["recocido"]["propuestas_hasta_el_optimo_mediana"]),
              "g1.tau0": num(rc["tau0"], 2), "g1.alfa": num(rc["alfa"], 2), "g1.P": num(rc["max_propuestas"])})
    d = cargar_resultado("control_d")
    filas = {}
    for x in d["datos"]["filas"]:
        filas.setdefault(x["B"], {})[x["esquema"]] = x
    v["tabla.g1_d"] = "\n".join(
        f"| {num(B)} | {pct(e['uniforme']['prob_optima'], 1)} | {pct(e['ucb1']['prob_optima'], 1)} | "
        f"{num(e['uniforme']['regret_medio_puntos'], 2)} | {num(e['ucb1']['regret_medio_puntos'], 2)} |"
        for B, e in sorted(filas.items()))
    reps = {x["repeticiones"] for x in d["datos"]["filas"]}
    assert len(reps) == 1
    v.update({"g1.d.reps": num(reps.pop()), "g1.d.optimo": pct(d["datos"]["optimo"]),
              "g1.d.B_min": num(min(filas)), "g1.d.B_max": num(max(filas)), "g1.d.num_B": num(len(filas)),
              "g1.d.ucb1_no_peor": str(all(e["ucb1"]["regret_medio_puntos"] <= e["uniforme"]["regret_medio_puntos"]
                                           for e in filas.values()))})
    assert v["g1.d.ucb1_no_peor"] == "True", "el texto dice que UCB1 tiene regret menor o igual en todos los B"
    e = cargar_resultado("control_e")["datos"]
    piezas = (("sh_temperatura", "S", "teoria", "SH + temperatura", "\\|S\\|"), ("coordenadas", "n", "cota", "Coordenadas (cota)", "n"),
              ("recocido", "n", "teoria", "Recocido", "n"), ("uniforme", "B", "teoria", "Uniforme", "B"),
              ("ucb1", "B", "teoria", "UCB1", "B"))
    lineas = []
    for clave, x, teo, rotulo, var in piezas:
        xs = [r[x] for r in e[clave]]
        pend = _pendiente_loglog(xs, [r["segundos"] for r in e[clave]])
        v[f"g1.e.pend.{clave}"] = num(pend, 2)
        v[f"g1.e.tam.{clave}"] = ", ".join(num(t) for t in xs)
        exacta = all(r["consultas"] == r[teo] for r in e[clave])
        cumple = all(r["consultas"] <= r[teo] for r in e[clave])
        assert cumple
        lineas.append(f"| {rotulo} | {var} = {v[f'g1.e.tam.{clave}']} | "
                      f"{'igual' if exacta else 'menor o igual'} | {num(pend, 2)} | "
                      f"{num(min(1e6 * r['segundos'] / r['consultas'] for r in e[clave]), 1)}–"
                      f"{num(max(1e6 * r['segundos'] / r['consultas'] for r in e[clave]), 1)} |")
    v["tabla.g1_e"] = "\n".join(lineas)
    v["g1.e.reps"] = num(cargar_resultado("control_e")["parametros"]["repeticiones_tiempo"])
    ks = {r["K"] for r in e["uniforme"] + e["ucb1"]}
    assert len(ks) == 1
    v["g1.e.K"] = num(ks.pop())
    m = re.fullmatch(r"B = (\d+), semilla 1", d["parametros"]["log"])
    assert m
    v["g1.d.B_log"] = num(int(m.group(1)))
    ent = cargar_resultado("entregas_piezas")["datos"]
    for nombre, x in ent.items():
        corto = nombre.removeprefix("entrega_")
        v[f"g1.ent.{corto}.config"] = _cfg(x["config"])
        v[f"g1.ent.{corto}.temp"] = num(x["config"]["temperatura"], 1)
        v[f"g1.ent.{corto}.p"] = pct(x["precision_busqueda"])
    # El texto dice que las dos entregas del subespacio son óptimas del subespacio (fuerza bruta de la Fase 7)
    sub = cargar_resultado("fase7_subespacio")["datos"]
    for corto in ("coordenadas_recocido", "uniforme_ucb1"):
        assert ent[f"entrega_{corto}"]["config"] in sub["optimas"]
        assert ent[f"entrega_{corto}"]["precision_busqueda"] == sub["optimo"]
    assert ent["entrega_sh_temperatura"]["config"] not in [dict(c) for c in sub["optimas"]]
    plan_ent = plan["entregas"]
    assert plan_ent["entrega_coordenadas_recocido"]["presupuesto_B"] == plan_ent["entrega_uniforme_ucb1"]["B"]
    # Prueba del modo instancias con el modelo real (T4, 7-dic) y su verificación contra el caché de la Fase 7
    vm = cargar_resultado("verificacion_modo_instancias")["datos"]
    pt, ej = vm["prueba_t4"], vm["ejemplo"]
    assert pt["coinciden_todas"] and pt["aciertos_t4"] == pt["aciertos_cache"]
    v.update({"vm.n": num(len(pt["instancias"])), "vm.ids": ", ".join(num(i) for i in pt["instancias"]),
              "vm.aciertos": num(pt["aciertos_t4"]), "vm.ej.ids": ", ".join(num(i) for i in ej["instancias"]),
              "vm.ej.n": num(len(ej["instancias"])),
              "vm.ej.esperada": pct(ej["precision_esperada"]["entrega.json"]["precision"])})
    fuente = (rutas_raiz() / "scripts" / "correr_con_datos.py").read_text(encoding="utf-8")
    v["vm.texto"] = num(int(re.search(r"^TEXTO = (\d+)", fuente, re.M).group(1)))
    v["g1.ent.B"] = num(plan_ent["entrega_uniforme_ucb1"]["B"])
    v["g1.ent.semilla"] = num(plan_ent["entrega_uniforme_ucb1"]["semilla_instancias"])
    return v


# ---------------------------------------------------------------- manual técnico (Fase 9)

# Descripción de cada elemento del árbol del repositorio (Figura del manual). El árbol se arma con los archivos
# que git rastrea: un elemento rastreado sin descripción hace fallar el armado, para que la figura no se desactualice.
ARBOL = [
    ("README.md", "descripción de la solución y guía rápida"),
    ("README_curso.md", "README original del curso"),
    ("CLAUDE.md", "contexto y reglas de trabajo del proyecto"),
    ("oraculo.py", "del curso, sin modificar (caja negra)"),
    ("ayudas.py", "del curso, sin modificar"),
    ("datos_visibles.json", "benchmark del curso, sin modificar"),
    ("proyecto_oraculo.ipynb", "plantilla del curso, sin modificar"),
    ("entrega.json", "configuración entregada"),
    ("entregas/", "una entrega por pieza de la segunda entrega, con su README"),
    ("datos_ejemplo/", "instancias de ejemplo para scripts/correr_con_datos.py"),
    ("pyproject.toml", "paquete oraculo_ada y dependencias opcionales"),
    (".gitignore", "excluye .venv/, cache/ y archivos locales"),
    ("src/oraculo_ada/", "paquete de la solución"),
    ("src/oraculo_ada/oraculos/", "interfaz común; oráculos real, sintético, subespacio y tabla"),
    ("src/oraculo_ada/algoritmos/", "fuerza bruta, Algoritmos 1 a 4, recocido y estrategias"),
    ("src/oraculo_ada/analisis/", "ajustes de la Fase 6 y análisis del subespacio"),
    ("src/oraculo_ada/experimentos/", "casos sintéticos y planes de experimento"),
    ("src/oraculo_ada/registro.py", "resultados con parámetros, semilla, hash de git y hardware"),
    ("src/oraculo_ada/rutas.py", "carpetas de caché y resultados (o variables de entorno)"),
    ("src/oraculo_ada/hardware.py", "hardware y versiones de los paquetes"),
    ("src/oraculo_ada/medicion.py", "cronómetro"),
    ("src/oraculo_ada/logs.py", "logs de ejecución legibles (encabezado con fecha, semilla y versiones)"),
    ("scripts/", "un script por experimento: plan y resultados"),
    ("scripts/informe/", "valores, armado y PDF del informe y del manual"),
    ("pruebas/", "pruebas con pytest, sin GPU"),
    ("resultados/", "{n} archivos JSON, CSV y MD: la fuente de todos los números"),
    ("figuras/", "{n} figuras generadas por scripts"),
    ("logs/", "{n} logs de ejecución generados por el código"),
    ("notebooks/", "búsqueda, evaluación, lanzador de la Fase 7 y diagnóstico"),
    ("notebooks/ejecuciones/", "{n} copias de notebooks con las salidas reales de Colab"),
    ("docs/", "informe, manual, derivaciones y material de referencia"),
    ("docs/informe_final/", "plantillas, capítulos generados e índice del informe"),
    ("docs/manual_tecnico/", "plantillas y capítulos generados del manual técnico"),
    ("docs/readme/", "plantilla del README"),
    ("docs/derivaciones/", "deducciones de T(n) y demostraciones por algoritmo"),
    ("docs/sustentacion/", "explicaciones intuitivas para la sustentación"),
    ("docs/referencia/", "enunciado, guía, entrega anterior y diapositivas del curso"),
    ("docs/Informe_tecnico_final_APA.pdf", "informe técnico final"),
    ("docs/Manual_tecnico.pdf", "manual técnico"),
    ("docs/correcciones_primera_entrega.md", "correcciones y trazabilidad de la retroalimentación"),
    ("docs/notas_informe_final.md", "notas de trabajo del informe"),
]


def _rastreados():
    import subprocess
    salida = subprocess.run(["git", "ls-files"], cwd=rutas_raiz(), capture_output=True, text=True, check=True).stdout
    return salida.splitlines()


def _arbol(rastreados):
    descritos = [r for r, _ in ARBOL]
    # todo archivo rastreado cae dentro de un elemento descrito
    for f in rastreados:
        assert any(f == r or (r.endswith("/") and f.startswith(r)) for r in descritos), f"sin descripción en ARBOL: {f}"
    lineas, ancho = [], max(len(r.rstrip("/").split("/")[-1]) + 2 * r.rstrip("/").count("/") + (1 if r.endswith("/") else 0)
                            for r in descritos) + 2
    for r, desc in ARBOL:
        if r.endswith("/"):
            directos = [f for f in rastreados if f.startswith(r) and "/" not in f[len(r):]]
            desc = desc.replace("{n}", num(len(directos)))
        nivel = r.rstrip("/").count("/")
        if r.startswith("src/oraculo_ada"):
            nivel -= 1                 # src/ solo contiene el paquete: se muestra como src/oraculo_ada/
        nombre = r if nivel == 0 else r.rstrip("/").split("/")[-1] + ("/" if r.endswith("/") else "")
        lineas.append(f"{'  ' * nivel + nombre:<{ancho}}{desc}")
    return "\n".join(lineas)


def _primer_parrafo(ruta):
    import ast
    doc = ast.get_docstring(ast.parse(ruta.read_text(encoding="utf-8"))) or ""
    texto = " ".join(doc.split("\n\n")[0].split())
    assert texto, f"{ruta}: sin docstring"
    texto = texto.replace("``", "`")                      # reStructuredText → Markdown
    return _codigo_en_nombres(texto).replace("|", "\\|")


# Nombres de archivo, rutas e identificadores (fase8_costo_fijo.py, resultados/, open_instruct, nvidia-smi):
# van como código, para que sus «_» no se lean como subíndices en el PDF.
_NOMBRE = re.compile(r"(?<![`\w/.])((?:[\w.-]+/)*[\w.-]*(?:_[\w.-]*|\.(?:py|json|md|ipynb|csv|txt|pdf)\b|/)"
                     r"(?:[\w.-]+/?)*)(?![`\w])")


def _codigo_en_nombres(texto):
    partes = re.split(r"(`[^`]*`)", texto)
    for i in range(0, len(partes), 2):
        partes[i] = _NOMBRE.sub(lambda m: f"`{m.group(1).rstrip('.')}`" + ("." if m.group(1).endswith(".") else ""),
                                partes[i])
    return "".join(partes)


def _salidas_notebook(ruta):
    import json
    nb = json.loads((rutas_raiz() / ruta).read_text(encoding="utf-8"))
    texto = ""
    for celda in nb["cells"]:
        for salida in celda.get("outputs", []):
            texto += "".join(salida.get("text", [])) + "".join(salida.get("data", {}).get("text/plain", []))
    return texto, nb


def valores_manual():
    import json
    import re
    raiz = rutas_raiz()
    v = {}
    rastreados = _rastreados()
    v["man.arbol"] = _arbol(rastreados)
    pruebas = sorted(f for f in rastreados if f.startswith("pruebas/") and f.endswith(".py"))
    v["tabla.man_pruebas"] = "\n".join(f"| `{f.split('/')[-1]}` | {_primer_parrafo(raiz / f)} |" for f in pruebas)
    scripts = sorted(f for f in rastreados if f.startswith("scripts/") and f.endswith(".py"))
    v["tabla.man_scripts"] = "\n".join(f"| `{f[len('scripts/'):]}` | {_primer_parrafo(raiz / f)} |" for f in scripts)
    v["man.num_pruebas_archivos"] = num(len([f for f in pruebas if f.split("/")[-1].startswith("test_")]))

    # Versiones: Python de Colab según la salida guardada del notebook de evaluación; Python local según los
    # metadatos de un resultado generado en el equipo local; paquetes fijados según la celda de instalación.
    texto, nb = _salidas_notebook("notebooks/notebook_evaluacion.ipynb")
    m = re.search(r'"python": "([\d.]+)"', texto)
    assert m, "el notebook de evaluación no tiene guardadas sus versiones"
    v["man.py_colab"] = m.group(1)
    meta = cargar_resultado("fase6_validacion")["metadatos"]
    assert not meta["hardware"]["colab"]
    v["man.py_local"] = meta["hardware"]["python"]
    v["man.torch_local"] = meta["hardware"]["torch"]
    fijadas = {}
    for ruta in ("notebooks/notebook_evaluacion.ipynb", "notebooks/lanzador_fase7.ipynb"):
        fuente = "".join("".join(c["source"]) for c in json.loads((raiz / ruta).read_text(encoding="utf-8"))["cells"])
        fijadas[ruta] = re.findall(r'"([A-Za-z_\-]+==[\d.]+)"', fuente)
    a, b = fijadas.values()
    assert a and a == b, "el notebook de evaluación y el lanzador deben fijar las mismas versiones"
    v["man.fijadas"] = ", ".join(f"`{x}`" for x in a)
    v["man.transformers"] = dict(x.split("==") for x in a)["transformers"]
    v["man.oi_hash"] = f"`{meta['open_instruct_hash']}`"

    # entrega.json tal como está en el repositorio
    v["man.entrega_json"] = (raiz / "entrega.json").read_text(encoding="utf-8").strip()
    entrega = json.loads(v["man.entrega_json"])
    v["man.grupo"] = f"`{entrega['grupo']}`"

    # Salida del notebook de evaluación guardada (regla 18): fuente, instancias, configuración y precisión
    m = re.search(r"Fuente:.*?PRECISIÓN:[^\n]*", texto, re.S)
    assert m, "el notebook de evaluación no tiene guardada la salida de la evaluación"
    v["man.eval_salida"] = m.group(0).rstrip()
    # El JSON guardado por la última celda corresponde a la entrega actual y a una T4 (regla 18)
    guardado = json.loads(re.findall(r'^\{\n "grupo".*?^\}', texto, re.S | re.M)[-1])  # el de la última celda
    assert guardado["semana"] == entrega["semana"] and guardado["config"] == entrega["config"], guardado
    assert "T4" in (guardado["versiones"].get("gpu") or ""), guardado["versiones"]
    assert f"{100 * guardado['precision']:.1f}%" in m.group(0), (guardado["precision"], m.group(0))

    # Tiempo de una evaluación nueva en la T4, del ajuste T(n) = a + b·n (resultados/fase7_tiempo.json)
    aj = cargar_resultado("fase7_tiempo")["datos"]["ajuste_a_mas_b_n"]
    n_b = cargar_resultado("fase8_datos")["datos"]["busqueda"]["instancias"]
    v["man.eval_n100_s"] = num(aj["a"] + aj["b"] * n_b, 0)
    v["man.eval_n100_min"] = num((aj["a"] + aj["b"] * n_b) / 60, 1)
    n_v = cargar_resultado("fase8_datos")["datos"]["validacion"]["instancias"]
    v["man.eval_val_s"] = num(aj["a"] + aj["b"] * n_v, 0)

    # El registro de la primera entrega no trae tiempos: la columna `segundos` es 0,0 en todas las filas,
    # porque las salidas del notebook se reprodujeron desde el caché (correcciones, N5).
    import csv
    with open(raiz / "resultados" / "registro_busqueda.csv", encoding="utf-8") as f:
        filas = list(csv.DictReader(f))
    assert filas and all(float(x["segundos"]) == 0.0 for x in filas)
    v["man.reg_filas"] = num(len(filas))
    return v
