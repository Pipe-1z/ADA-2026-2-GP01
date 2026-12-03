"""Comparación pareada de McNemar entre la configuración entregada y la anterior (informe §7.6). Sin GPU.

Compara, instancia por instancia, (5, 7, 0, 5, 1) y (0, 0, 0, 5, 1), con temperatura 0,0 y semilla 1, sobre las
100 instancias de búsqueda y las 87 de validación. Los veredictos salen del caché de la T4 recalificado con
open-instruct a4cd966 (``MyDrive/proyecto_oraculo/fase7_a4cd966/cache/cache_oraculo.json``, copiado a
``cache/cache_oraculo_fase7.json``; el ``cache/cache_oraculo.json`` local es el original sin recalificar), consultado con el oráculo del curso
**sin modelo**: si falta una respuesta, se detiene (``ConsultaFueraDeCache``) en lugar de generarla.

Prueba: McNemar exacta bilateral. Con b = instancias que pasan solo con la entregada y c = las que pasan solo
con la anterior, p = min(1, 2·P(X ≤ min(b, c))) con X ~ Binomial(b + c, 1/2). El p se reporta tal cual; no
decide nada (la entrega se decidió con la regla del margen, fijada antes).

Uso:
  python scripts/fase8_mcnemar.py --plan       escribe resultados/fase8_mcnemar_plan.json (se sube antes de correr)
  python scripts/fase8_mcnemar.py              corre la comparación → resultados/fase8_mcnemar.json
  python scripts/fase8_mcnemar.py --cache RUTA usa otro archivo de caché de la T4 (por defecto cache/cache_oraculo_fase7.json)
"""

import argparse
import math

from oraculo_ada import rutas
from oraculo_ada.experimentos.plan import escribir_plan, exigir_plan_en_git
from oraculo_ada.registro import guardar_resultado

RANURAS = ["rol", "estrategia", "formato", "estilo", "cierre"]
PLAN = {
    "descripcion": "McNemar exacta entre la configuración entregada y la anterior, en búsqueda y en validación, "
                   "desde el caché de la T4 (a4cd966), sin GPU",
    "configuraciones": {"entregada": [5, 7, 0, 5, 1], "anterior": [0, 0, 0, 5, 1]},
    "temperatura": 0.0,
    "semilla_oraculo": 1,
    "particiones": ["busqueda", "validacion"],
    "prueba": "McNemar exacta bilateral: p = min(1, 2·P(X ≤ min(b, c))), X ~ Binomial(b + c, 1/2)",
    "fuente": "caché de la T4 recalificado con a4cd966 (19.832 respuestas), copia local de MyDrive/proyecto_oraculo/fase7_a4cd966/cache/cache_oraculo.json en cache/cache_oraculo_fase7.json; oráculo del curso sin modelo",
    "correccion_del_plan": "la primera versión (commit 81f8a23) decía MyDrive/proyecto_oraculo/, que es el caché original de la primera entrega; se corrigió antes de correr, sin cambiar ningún parámetro",
    "consultas_nuevas_permitidas": 0,
    "uso": "se reporta el p tal cual en el informe (§7.6); no cambia entrega.json ni la regla del margen",
}


def config(indices):
    return {**dict(zip(RANURAS, indices)), "temperatura": PLAN["temperatura"]}


def mcnemar_exacta(b, c):
    d = b + c
    if d == 0:
        return 1.0
    cola = sum(math.comb(d, i) for i in range(min(b, c) + 1)) / 2 ** d
    return min(1.0, 2 * cola)


def aciertos(curso, cfg, instancias, semilla):
    r = curso.evaluar(cfg, instancias, semilla=semilla)
    if r.n != len(instancias):
        raise RuntimeError("el oráculo no respondió todas las instancias")
    fallan = {str(t["id"]) for t in r.trazas}
    return {str(x["id"]) for x in instancias} - fallan


def comparar(pasa_a, pasa_b, ids):
    b, c = len(pasa_a - pasa_b), len(pasa_b - pasa_a)
    return {"instancias": len(ids), "aciertos_entregada": len(pasa_a), "aciertos_anterior": len(pasa_b),
            "pasan_las_dos": len(pasa_a & pasa_b), "fallan_las_dos": len(ids) - len(pasa_a | pasa_b),
            "solo_entregada": b, "solo_anterior": c, "p_mcnemar_exacta": mcnemar_exacta(b, c),
            "ids_solo_entregada": sorted(pasa_a - pasa_b, key=int), "ids_solo_anterior": sorted(pasa_b - pasa_a, key=int)}


def correr(ruta_cache):
    _, huella = exigir_plan_en_git("fase8_mcnemar_plan")
    from oraculo_ada.oraculos.real import oraculo_curso_desde_cache

    rutas.preparar_modulos_del_curso()
    from ayudas import cargar_datos, dividir

    busqueda, validacion = dividir(cargar_datos(str(rutas.RAIZ / "datos_visibles.json")))
    curso = oraculo_curso_desde_cache(ruta_cache, busqueda, validacion)
    particiones = {"busqueda": busqueda, "validacion": validacion}
    datos = {"huella_del_plan": huella, "cache": str(ruta_cache.name)}
    for nombre in PLAN["particiones"]:
        inst = particiones[nombre]
        pasa = {k: aciertos(curso, config(v), inst, PLAN["semilla_oraculo"]) for k, v in PLAN["configuraciones"].items()}
        datos[nombre] = comparar(pasa["entregada"], pasa["anterior"], [x["id"] for x in inst])
    # Control del caché: debe estar recalificado con a4cd966. La anterior da 13/100 en búsqueda con a4cd966 y
    # 14/100 con los verificadores de la primera entrega; la entregada, la precisión del paso entrega.
    from oraculo_ada.registro import cargar_resultado
    e = cargar_resultado("fase7_entrega")["datos"]
    esperado = {"aciertos_anterior": round(e["actual"] * len(busqueda)),
                "aciertos_entregada": round(e["precision_nueva"] * len(busqueda))}
    obtenido = {k: datos["busqueda"][k] for k in esperado}
    if obtenido != esperado:
        raise SystemExit(f"el caché no reproduce fase7_entrega.json ({obtenido} frente a {esperado}): "
                         "¿es el caché original sin recalificar con a4cd966?")
    if datos["validacion"]["aciertos_entregada"] != e["validacion"]["aciertos"]:
        raise SystemExit("la validación de la entregada no coincide con fase7_entrega.json")
    guardar_resultado("fase8_mcnemar", descripcion=PLAN["descripcion"], parametros=PLAN,
                      semilla=PLAN["semilla_oraculo"], datos=datos)
    for nombre in PLAN["particiones"]:
        d = datos[nombre]
        print(f"{nombre:10s} entregada {d['aciertos_entregada']}/{d['instancias']}  anterior "
              f"{d['aciertos_anterior']}/{d['instancias']}  solo entregada {d['solo_entregada']}  solo anterior "
              f"{d['solo_anterior']}  p = {d['p_mcnemar_exacta']:.4g}")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--plan", action="store_true")
    p.add_argument("--cache", default=None)
    args = p.parse_args()
    if args.plan:
        print("plan escrito en", escribir_plan("fase8_mcnemar_plan", PLAN))
        return
    from pathlib import Path
    correr(Path(args.cache) if args.cache else rutas.dir_cache() / "cache_oraculo_fase7.json")


if __name__ == "__main__":
    main()
