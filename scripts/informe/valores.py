"""Valores del informe final: cada número que aparece en el texto sale de aquí (CLAUDE.md, regla 4).

Cada clave se calcula desde un archivo de ``resultados/`` (o, para los parámetros de análisis como δ,
se declara aquí con su justificación). ``armar.py`` reemplaza ``{{clave}}`` en las plantillas de
``docs/informe_final/capitulos/`` por el texto de esta tabla y falla si una clave no existe.

Formato: coma decimal y punto de miles, como la primera entrega (APA 7 en español).
"""

import math

from oraculo_ada.registro import cargar_resultado

# Parámetros de análisis (no son resultados): nivel de confianza de las cotas de Hoeffding.
DELTA = 0.05
# Margen de entrega decidido el 22-nov-2026 antes de ver resultados (CLAUDE.md, regla 16); se comprueba
# contra el texto de la regla guardada en resultados/fase7_entrega.json.
MARGEN_ENTREGA = 0.03


def num(x, decimales=0):
    texto = f"{x:,.{decimales}f}"
    return texto.replace(",", "X").replace(".", ",").replace("X", ".")


def pct(x, decimales=0):
    return f"{num(100 * x, decimales)} %"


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
